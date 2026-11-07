"""Local, non-authoritative IPSW inspection. Never contacts or changes a device."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
import hashlib
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import stat
import struct
import zipfile
import zlib
from xml.parsers import expat

MAX_MANIFEST = 16 * 1024 * 1024
MAX_CENTRAL = 32 * 1024 * 1024
MAX_MEMBERS = 20000
MAX_IDENTITIES = 512
CHUNK = 1024 * 1024
SOURCES = (
    'https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web',
    'https://support.apple.com/en-us/118106',
    'https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/idevicerestore.c',
)
EXECUTION_BLOCKERS = (
    'Local preflight is NOT execution authorization. v0.6 has a separate optional experimental signed ERASE adapter with fresh device/file/tool binding and typed irreversible-loss confirmation.',
    'Keep My Data execution remains disabled: no validated non-erasing update contract, never automatic update-to-erase fallback.',
    'Erase Device preference is NOT consent. Current trusted idevicerestore/irecovery, complete observed ECID/board/chip identity, compatible official firmware and Apple authorization are prerequisites.',
    'No physical restore tested; Activation Lock may remain; no guarantee of repair or protected-data recovery.',
)

class FirmwareError(ValueError):
    pass

class FirmwareCancelled(FirmwareError):
    pass

def _cancel(event):
    if event is not None and event.is_set():
        raise FirmwareCancelled('Firmware work cancelled; no device action performed')

def _text(value, pattern, label, optional=False):
    if optional and value in (None, ''):
        return ''
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise FirmwareError('Malformed ' + label)
    return value

def number(value, optional=False):
    if optional and value in (None, ''):
        return None
    if isinstance(value, bool):
        raise FirmwareError('Boolean hardware identifier is invalid')
    if isinstance(value, int):
        n = value
    elif isinstance(value, str) and re.fullmatch(r'(?:0[xX][0-9a-fA-F]{1,16}|[0-9]{1,20})', value):
        n = int(value, 16 if value.lower().startswith('0x') else 10)
    else:
        raise FirmwareError('Hardware identifier requires an integer, decimal or explicit 0x hex')
    if not 0 <= n <= 0xFFFFFFFFFFFFFFFF:
        raise FirmwareError('Hardware identifier out of bounds')
    return n

@dataclass(frozen=True)
class Stamp:
    size: int
    mtime_ns: int
    ctime_ns: int
    device: int
    inode: int

def _stamp(st):
    if not stat.S_ISREG(st.st_mode):
        raise FirmwareError('Firmware must be a regular file')
    return Stamp(st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_dev, st.st_ino)

def _path(path):
    p = Path(path).absolute()
    if p.is_symlink():
        raise FirmwareError('Symlink firmware selections are refused')
    _stamp(p.stat())
    return p.resolve(strict=True)

@dataclass(frozen=True)
class BuildIdentity:
    index: int
    device_class: str
    chip_id: int | None
    board_id: int | None
    variant: str
    restore_behavior: str

@dataclass(frozen=True)
class FirmwareReport:
    path: str
    stamp: Stamp
    sha256: str
    product_version: str
    build_version: str
    supported_products: tuple[str, ...]
    identities: tuple[BuildIdentity, ...]
    members: int
    authenticity: str = 'UNKNOWN: local ZIP/plist claims are untrusted; SHA256 is a change fingerprint, not Apple authenticity/signing proof'
    signing: str = 'UNKNOWN: no online device-personalized Apple authorization performed'
    payload_validation: str = 'NOT VERIFIED: only bounded metadata read; payload CRCs/signatures/components not validated'

class _UniqueDict(dict):
    def __setitem__(self, key, value):
        if key in self:
            raise FirmwareError('Duplicate plist dictionary key')
        super().__setitem__(key, value)

def _binary_bounds(data, cancel):
    # Preflight binary object lengths/references before plistlib can allocate containers.
    if len(data) < 40:
        raise FirmwareError('Truncated binary plist')
    width, ref_width, count, root, table = struct.unpack('>6xBBQQQ', data[-32:])
    if width not in (1,2,4,8) or ref_width not in (1,2,4,8) or not 1 <= count <= 200000 or root >= count or table < 8 or table+count*width != len(data)-32:
        raise FirmwareError('Binary plist object table bounds exceeded')
    offsets = [int.from_bytes(data[table+i*width:table+(i+1)*width], 'big') for i in range(count)]
    if len(set(offsets)) != count or min(offsets) < 8 or max(offsets) >= table:
        raise FirmwareError('Aliased/out-of-bounds binary plist objects')
    refs = 0
    ordered = sorted(offsets)+[table]
    for index, offset in enumerate(ordered[:-1]):
        _cancel(cancel)
        kind, length = data[offset] >> 4, data[offset] & 15
        start = offset+1
        if kind in (4,5,6,10,13) and length == 15:
            if start >= ordered[index+1] or data[start] >> 4 != 1 or data[start] & 15 > 3:
                raise FirmwareError('Binary plist length bounds invalid')
            n = 1 << (data[start] & 15); start += 1
            if start+n > ordered[index+1]:raise FirmwareError('Truncated binary length')
            length = int.from_bytes(data[start:start+n], 'big');start += n
        if kind == 0: size = 0
        elif kind in (1,2):
            if length > 4:raise FirmwareError('Oversized binary scalar')
            size = 1 << length
        elif kind == 3: size = 8
        elif kind in (4,5): size = length
        elif kind == 6: size = length*2
        elif kind == 8: size = length+1
        elif kind in (10,13):
            refs += length*(2 if kind == 13 else 1)
            size = length*ref_width*(2 if kind == 13 else 1)
        else: raise FirmwareError('Unsupported binary plist object type')
        if start+size > ordered[index+1] or refs > 500000:
            raise FirmwareError('Overlapping/oversized binary plist objects')

def _plist(data, cancel):
    if data.startswith(b'bplist00'):
        _binary_bounds(data, cancel)
    else:
        parser = expat.ParserCreate()
        depth = nodes = 0
        def start(name, attrs):
            nonlocal depth, nodes
            depth += 1; nodes += 1
            if depth > 64 or nodes > 200000:
                raise FirmwareError('XML plist structure bounds exceeded')
        def end(name):
            nonlocal depth
            depth -= 1
        def entity(*args):
            raise FirmwareError('XML entities are forbidden')
        def doctype(name, sysid, pubid, internal):
            if internal:
                raise FirmwareError('Internal XML DTD is forbidden')
        parser.StartElementHandler = start; parser.EndElementHandler = end
        parser.EntityDeclHandler = entity; parser.StartDoctypeDeclHandler = doctype
        for offset in range(0, len(data), 131072):
            _cancel(cancel); parser.Parse(data[offset:offset+131072], False)
        parser.Parse(b'', True)
    _cancel(cancel)
    obj = plistlib.loads(data, dict_type=_UniqueDict)
    if not isinstance(obj, dict):
        raise FirmwareError('BuildManifest must be a plist dictionary')
    return obj

def _central_bound(stream, size, cancel=None):
    """Bound Python ZipFile central-directory allocation before constructing it."""
    stream.seek(max(0, size-65557)); tail = stream.read(65557)
    pos = tail.rfind(b'PK\x05\x06')
    if pos < 0 or pos + 22 > len(tail):
        raise FirmwareError('Missing ZIP end-of-central-directory')
    eocd = size-len(tail)+pos
    _, disk, cd_disk, local_n, total_n, cd_size, cd_offset, comment = struct.unpack('<4s4H2IH', tail[pos:pos+22])
    if pos+22+comment != len(tail) or disk or cd_disk or local_n != total_n:
        raise FirmwareError('Ambiguous/trailing or multi-disk ZIP unsupported')
    if eocd >= 20:
        stream.seek(eocd-20); locator = stream.read(20)
    else:
        locator = b''
    directory_end = eocd
    if locator.startswith(b'PK\x06\x07'):
        _, z_disk, z_offset, disks = struct.unpack('<4sIQI', locator)
        if z_disk or disks != 1 or z_offset+56 > eocd-20:
            raise FirmwareError('Invalid ZIP64 locator')
        directory_end = z_offset
        stream.seek(z_offset); header = stream.read(56)
        sig, record_size, _, _, disk, cd_disk, local_n, total_n, cd_size, cd_offset = struct.unpack('<4sQ2H2I4Q', header)
        if sig != b'PK\x06\x06' or not 44 <= record_size <= 1024 or z_offset+12+record_size != eocd-20 or disk or cd_disk or local_n != total_n:
            raise FirmwareError('Invalid ZIP64 directory')
    if total_n > MAX_MEMBERS or cd_size > MAX_CENTRAL or cd_offset+cd_size != directory_end:
        raise FirmwareError('ZIP member count/directory bounds exceeded')
    # Do not trust the EOCD's count: ZipFile otherwise allocates every entry found.
    stream.seek(cd_offset);end=cd_offset+cd_size;found=0
    while stream.tell() < end:
        _cancel(cancel);header=stream.read(46)
        if len(header)!=46 or not header.startswith(b'PK\x01\x02'):
            raise FirmwareError('Malformed central-directory record')
        filename,extra,comment=struct.unpack_from('<3H',header,28)
        found += 1
        if found > MAX_MEMBERS or stream.tell()+filename+extra+comment > end:
            raise FirmwareError('Actual central-directory entries exceed bounds')
        stream.seek(filename+extra+comment,1)
    if stream.tell()!=end or found!=total_n:
        raise FirmwareError('Misleading central-directory count/size')

def inspect_ipsw(path, cancel=None, progress=None) -> FirmwareReport:
    _cancel(cancel); p = _path(path)
    try:
        with p.open('rb') as stream:
            handle_stat = os.fstat(stream.fileno())
            path_stat = p.stat()
            if not os.path.samestat(handle_stat, path_stat):
                raise FirmwareError('Firmware pathname does not name the opened file')
            before = _stamp(handle_stat)
            path_before = _stamp(path_stat)
            _central_bound(stream, before.size, cancel)
            stream.seek(0)
            with zipfile.ZipFile(stream) as archive:
                entries = archive.infolist()
                if not 1 <= len(entries) <= MAX_MEMBERS:
                    raise FirmwareError('ZIP member count unsupported')
                names = set(); manifests = []
                for entry in entries:
                    _cancel(cancel)
                    name = entry.filename
                    parts = PurePosixPath(name).parts
                    if entry.orig_filename != name or len(name) > 1024 or '\\' in name or '\x00' in entry.orig_filename or any(ord(c)<32 or ord(c)==127 for c in name) or name.startswith('/') or ':' in name or '//' in name or any(x in ('.','..') for x in name.split('/')):
                        raise FirmwareError('Unsafe/ambiguous ZIP member name')
                    normalized = name.rstrip('/').casefold()
                    if normalized in names:
                        raise FirmwareError('Duplicate/case-colliding ZIP members')
                    names.add(normalized)
                    if entry.flag_bits & 1:
                        raise FirmwareError('Encrypted ZIP members are unsupported')
                    mode = (entry.external_attr >> 16) & 0xFFFF
                    if stat.S_ISLNK(mode):
                        raise FirmwareError('ZIP symlink members are unsupported')
                    if parts and parts[-1].casefold() == 'buildmanifest.plist':
                        if name != 'BuildManifest.plist':
                            raise FirmwareError('Ambiguous/non-root BuildManifest.plist')
                        manifests.append(entry)
                if len(manifests) != 1:
                    raise FirmwareError('Exactly one root BuildManifest.plist required')
                entry = manifests[0]
                if not 0 < entry.file_size <= MAX_MANIFEST or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    raise FirmwareError('Manifest size/compression unsupported')
                with archive.open(entry) as source:
                    chunks = []; size = 0
                    while True:
                        _cancel(cancel); chunk = source.read(min(131072, MAX_MANIFEST+1-size))
                        if not chunk: break
                        chunks.append(chunk); size += len(chunk)
                        if size > MAX_MANIFEST:
                            raise FirmwareError('Manifest expansion limit exceeded')
                manifest = _plist(b''.join(chunks), cancel)
            products = manifest.get('SupportedProductTypes')
            if not isinstance(products, list) or not 1 <= len(products) <= 512:
                raise FirmwareError('SupportedProductTypes missing/malformed')
            products = tuple(_text(x, r'[A-Za-z]+[0-9]{1,4},[0-9]{1,4}', 'ProductType') for x in products)
            if len(set(products)) != len(products):
                raise FirmwareError('Duplicate ProductTypes')
            version = _text(manifest.get('ProductVersion'), r'[0-9]{1,3}(?:\.[0-9]{1,3}){0,3}', 'ProductVersion')
            build = _text(manifest.get('ProductBuildVersion'), r'[A-Za-z0-9]{1,32}', 'ProductBuildVersion')
            identities = manifest.get('BuildIdentities')
            if not isinstance(identities, list) or not 1 <= len(identities) <= MAX_IDENTITIES:
                raise FirmwareError('BuildIdentities missing/malformed')
            parsed = []
            for index, identity in enumerate(identities):
                if not isinstance(identity, dict) or not isinstance(identity.get('Info'), dict):
                    raise FirmwareError('Malformed BuildIdentity/Info')
                info = identity['Info']
                parsed.append(BuildIdentity(index,
                    _text(info.get('DeviceClass'), r'[A-Za-z0-9_-]{1,40}', 'DeviceClass', True).lower(),
                    number(identity.get('ApChipID'), True), number(identity.get('ApBoardID'), True),
                    _text(info.get('Variant'), r'[A-Za-z0-9 ()_.-]{1,160}', 'Variant', True),
                    _text(info.get('RestoreBehavior'), r'[A-Za-z]{1,32}', 'RestoreBehavior', True)))
            stream.seek(0); digest = hashlib.sha256(); done = 0
            while True:
                _cancel(cancel); block = stream.read(CHUNK)
                if not block: break
                digest.update(block); done += len(block)
                if progress: progress(done, before.size)
            _cancel(cancel)
            after_handle = os.fstat(stream.fileno())
            after_path = p.stat()
            # Windows stat/fstat may disagree on ctime meaning (CPython #157671).
            # Compare each API to its own initial value, plus same-file identity.
            if before != _stamp(after_handle) or path_before != _stamp(after_path) or not os.path.samestat(after_handle, after_path) or done != before.size:
                raise FirmwareError('Firmware changed during inspection; discard results')
            return FirmwareReport(str(p), path_before, digest.hexdigest(), version, build, products, tuple(parsed), len(entries))
    except FirmwareError:
        raise
    except (OSError, ValueError, TypeError, KeyError, OverflowError, struct.error, zipfile.BadZipFile, RuntimeError, expat.ExpatError, RecursionError, zlib.error) as exc:
        raise FirmwareError('Invalid/unreadable IPSW metadata: ' + type(exc).__name__) from exc

@dataclass(frozen=True)
class DeviceIdentity:
    product_type: str = ''
    hardware_model: str = ''
    chip_id: int | None = None
    board_id: int | None = None
    current_version: str = ''
    source: str = 'user-entered'
    identifier: str = field(default='', repr=False)
    identifier_kind: str = ''
    def __post_init__(self):
        _text(self.product_type, r'[A-Za-z]+[0-9]{1,4},[0-9]{1,4}', 'device ProductType', True)
        _text(self.hardware_model, r'[A-Za-z0-9_-]{1,40}', 'device hardware model', True)
        _text(self.current_version, r'[0-9]{1,3}(?:\.[0-9]{1,3}){0,3}', 'current device version', True)
        for value in (self.chip_id, self.board_id):
            if value is not None:
                if not isinstance(value, int): raise FirmwareError('Parsed hardware IDs must be integers')
                number(value)
        if self.source not in ('user-entered','observed-libimobiledevice','observed-libirecovery'):
            raise FirmwareError('Unsupported identity provenance')

@dataclass(frozen=True)
class PreparedRecovery:
    firmware: FirmwareReport
    target: DeviceIdentity
    preference: str
    backup: str
    compatibility: str
    identity_index: int | None
    reasons: tuple[str, ...]
    execution: str = 'BLOCKED'
    signing: str = 'UNKNOWN'
    lock_status: str = 'UNKNOWN'
    consent: str = 'NOT REQUESTED: preference is not authorization; use a separate experimental execution session'
    def summary(self):
        result = asdict(self)
        result['target'].pop('identifier')
        result['target']['identifier_present'] = bool(self.target.identifier)
        result['blockers'] = list(EXECUTION_BLOCKERS)
        result['sources'] = list(SOURCES)
        result['data_accessibility'] = 'UNKNOWN'
        result['device_actions_performed'] = False
        return result

def prepare_recovery(report, target=None, preference='keep', backup='unknown'):
    if preference not in ('keep','erase') or backup not in ('yes','no','unknown'):
        raise FirmwareError('Invalid preference or backup context')
    target = target or DeviceIdentity()
    reasons = []; state = 'INCOMPLETE'; selected = None
    if target.product_type and target.product_type not in report.supported_products:
        state = 'INCOMPATIBLE'; reasons.append('ProductType is not in local manifest claims')
    else:
        candidates = list(report.identities)
        for attribute, value in (('device_class', target.hardware_model.lower()), ('chip_id', target.chip_id), ('board_id', target.board_id)):
            if value not in ('', None):
                known = [x for x in candidates if getattr(x, attribute) not in ('', None)]
                matches = [x for x in candidates if getattr(x, attribute) == value]
                unknown = [x for x in candidates if getattr(x, attribute) in ('', None)]
                if known and not matches and not unknown:
                    state = 'INCOMPATIBLE'; reasons.append('Known board/chip/hardware identity mismatch'); break
                candidates = matches + unknown
        if state != 'INCOMPATIBLE':
            expected = ('Customer Upgrade Install (IPSW)', 'Update') if preference == 'keep' else ('Customer Erase Install (IPSW)', 'Erase')
            variants = [x for x in candidates if (x.variant, x.restore_behavior) == expected]
            if not variants:
                reasons.append('Required exact retail variant/behavior not established; no update-to-erase fallback')
            elif len(variants) != 1:
                reasons.append('Multiple matching build identities; selection is ambiguous and never guessed')
            else:
                candidate = variants[0]
                complete = bool(target.product_type and target.hardware_model and target.chip_id is not None and target.board_id is not None and candidate.device_class and candidate.chip_id is not None and candidate.board_id is not None)
                if complete:
                    selected = candidate.index
                    if target.source == 'user-entered':
                        reasons.append('Manual values coincide with metadata claims only; no observed-device compatibility established')
                    else:
                        state = 'LOCAL_METADATA_MATCH_ONLY'
                        reasons.append('Observed fields coincide with untrusted local metadata; NOT ready to flash')
                else:
                    reasons.append('Exact ProductType, hardware model, ApChipID and ApBoardID are required from an observed target')
    if not target.current_version:
        reasons.append('Current installed iOS version UNKNOWN; no upgrade/downgrade or data-preservation prediction.')
    elif (tuple(map(int, report.product_version.split('.'))) + (0,)*4)[:4] < (tuple(map(int, target.current_version.split('.'))) + (0,)*4)[:4]:
        reasons.append('Requested firmware appears older than reported installed iOS: downgrade/data-loss risk; no downgrade authorization inferred.')
    reasons += ['Apple signing/authorization and firmware authenticity remain UNKNOWN.',
                'Activation Lock, carrier, SIM and MDM status are not inferred or removed.',
                'Keep My Data is not a preservation guarantee; Erase Device destroys data if separately confirmed and executed.',
                'Backup status: ' + backup + '; protected-data accessibility is UNKNOWN.']
    if backup != 'yes': reasons.append('STOP before any erasing operation: no usable backup is confirmed; loss may be irreversible.')
    return PreparedRecovery(report, target, preference, backup, state, selected, tuple(reasons))

def validate_prepared(plan, cancel=None, progress=None):
    """Re-read metadata AND hash; mtime/size alone never suffice. No execution."""
    current = inspect_ipsw(plan.firmware.path, cancel, progress)
    if current != plan.firmware:
        raise FirmwareError('Prepared firmware changed; discard plan and any consent')
    return {'file_binding':'UNCHANGED_AT_CHECK', 'execution':'BLOCKED', 'device_actions_performed':False,
            'notice':'Device identity freshness is not validated; this check never grants execution authorization'}

def execute_recovery(*args, **kwargs):
    raise FirmwareError('BLOCKED: unbound legacy execution entry. Use an explicitly confirmed restore session. ' + ' '.join(EXECUTION_BLOCKERS))
