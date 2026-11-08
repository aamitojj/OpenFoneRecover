"""Experimental normal signed ERASE adapter. No device commands run on import.

All development tests inject runners/observers. Keep-data execution is unsupported.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
import hashlib
import math
import struct
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from threading import Lock
import time
import uuid
import zipfile

from .devices import _run
from .recovery_info import parse_query
from .firmware import (DeviceIdentity,FirmwareError,prepare_recovery,validate_prepared, _stamp)

UPSTREAM = 'ae8cfb4aa919000b283a0fe7db96b1a321a010d3'
CONSENT_SECONDS = 300

def require_fresh(session_created, consent_created):
    """Launch only while BOTH original monotonic ages are in [0, 300).

    Call after slow checks and at the actual process boundary. Never use this
    to stop a process that already started. Delegation must preserve both ages.
    """
    now = time.monotonic()
    if not all(math.isfinite(value) and 0 <= now-value < CONSENT_SECONDS
               for value in (session_created, consent_created)):
        raise RestoreError("Authorization expired; prepare and confirm again; no further device-changing launch authorized")

ERASE_VARIANT = 'Customer Erase Install (IPSW)'
REQUIRED = ('--ecid','--erase','--variant','--no-input','--plain-progress','--logfile','--cache-path')

class RestoreError(FirmwareError): pass

def file_hash(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        while chunk:=stream.read(1024*1024):h.update(chunk)
    return h.hexdigest()

def tool(name):
    from .runtime import optional_tool
    value=optional_tool(name)
    if value is None:raise RestoreError('Install trusted current upstream '+name+' unavailable: reinstall the matching complete bundle or install reviewed tools for source use. See docs/OPERATIONS-v0.8.md')
    path=Path(value).resolve(strict=True)
    if not path.is_file():raise RestoreError('Backend is not a regular executable file')
    if os.name=='nt':
        with path.open('rb') as binary:
            header=binary.read(64)
            offset=int.from_bytes(header[60:64],'little') if len(header)==64 else 0
            if path.suffix.lower()!='.exe' or header[:2]!=b'MZ' or not 64<=offset<=1024*1024:
                raise RestoreError('Windows requires a native AMD64 EXE, not a script/wrapper')
            binary.seek(offset);pe=binary.read(6)
            if pe[:4]!=b'PE\x00\x00' or pe[4:]!=b'\x64\x86':raise RestoreError('Windows backend architecture must be AMD64')
    return str(path)

@dataclass(frozen=True)
class Backend:
    path: str
    sha256: str
    version: str
    query_path: str
    query_sha256: str
    source_review: str = UPSTREAM
    native_files: tuple = ()
    native_directory: str = ''

def verify_secure_stack():
    from .activation import probe_activation
    approved=probe_activation()
    if Path(tool('idevicerestore')).resolve().parent!=Path(approved.directory).resolve():raise RestoreError('Restore requires reviewed TLS-verifying native stack, not unpatched PATH backend')
    return approved

def probe_backend(*,verify_profile=None):
    approved=(verify_profile or verify_secure_stack)()
    path=tool('idevicerestore');query=tool('irecovery')
    digest=file_hash(path);qdigest=file_hash(query)
    version=read_tool([path,'--version'],timeout=8)
    help_result=read_tool([path,'--help'],timeout=8)
    if version.returncode or help_result.returncode:raise RestoreError('Backend version/help check failed')
    # Source-reviewed help/version cases return before USB discovery/network init.
    text=version.stdout.strip()
    contract=re.fullmatch(r'idevicerestore ([0-9][0-9A-Za-z.+_-]{0,100}) \(libirecovery ([0-9]+\.[0-9]+\.[0-9]+)(?:[-+][A-Za-z0-9._+-]+)?, libtatsu ([0-9]+\.[0-9]+\.[0-9]+)(?:[-+][A-Za-z0-9._+-]+)?\)',text)
    if not contract or tuple(map(int,contract[2].split('.')))<(1,3,0) or tuple(map(int,contract[3].split('.')))<(1,0,4):
        raise RestoreError('Requires modern source-reviewed idevicerestore with libirecovery >=1.3.0/libtatsu >=1.0.4 provenance; old 1.0.0 packages unsupported')
    if any(not re.search(re.escape(flag)+r'(?=[ =\t\n])',help_result.stdout) for flag in REQUIRED):
        raise RestoreError('Backend lacks source-reviewed required flags; no compatibility guessing')
    if file_hash(path)!=digest or file_hash(query)!=qdigest:raise RestoreError('Tool changed during capability check')
    return Backend(path,digest,text,query,qdigest,native_files=approved.files if approved else (),native_directory=approved.directory if approved else '')

def read_tool(argv, timeout):
    try:return _run(argv,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired,ValueError,UnicodeError) as exc:
        raise RestoreError('Read-only backend check failed: '+type(exc).__name__+' (arguments/identifiers withheld)') from None

def canonical_ecid(value):
    if not isinstance(value,str) or not re.fullmatch(r'0x[0-9a-fA-F]{1,16}',value):
        raise RestoreError('ECID must be a nonzero explicit 0x hexadecimal observed identifier')
    n=int(value,16)
    if n==0:raise RestoreError('Zero ECID is not a target')
    return f'0x{n:016x}'

def observe_target(ecid,backend):
    ecid=canonical_ecid(ecid)
    result=read_tool([backend.query_path,'-i',ecid,'-q'],timeout=12)
    if result.returncode:raise RestoreError('Selected target inaccessible: device/driver/trust/USB state may have changed')
    observation=parse_query(result.stdout)
    return target_from_observation(observation),observation['mode']

def target_from_observation(observation):
    if observation.get('mode') not in ('recovery','dfu'):raise RestoreError('Only ordinary Recovery/DFU targets supported; no WTF/Port DFU/KIS/exploit paths')
    ecid=canonical_ecid(observation.get('ecid',''))
    product=observation.get('product_type','')
    if not re.fullmatch(r'iPhone[0-9]{1,3},[0-9]{1,3}',product):raise RestoreError('Experimental operation scope: exact observed iPhone ProductType required')
    try:
        chip=int(observation.get('chip_id',''),16);board=int(observation.get('board_id',''),16)
    except (ValueError,TypeError):raise RestoreError('Observed chip/board IDs required') from None
    if chip<0x7000:raise RestoreError('Legacy pre-Image4 hardware is outside this adapter scope')
    return DeviceIdentity(product,observation.get('hardware_model','').lower(),chip,board,
        source='observed-libirecovery',identifier=ecid,identifier_kind='ECID')

def _target_tuple(target):
    return (target.product_type,target.hardware_model.lower(),target.chip_id,target.board_id,canonical_ecid(target.identifier))

def _eligible(plan):
    if plan.preference!='erase':raise RestoreError('Keep My Data execution disabled: no validated non-erasing update contract; NEVER fall back to erase')
    target=plan.target
    if target.source!='observed-libirecovery' or target.identifier_kind!='ECID':raise RestoreError('Requires an actual recovery/DFU observation, not manual fields, UDID-only or generic PnP')
    canonical_ecid(target.identifier)
    checked=prepare_recovery(plan.firmware,target,'erase',plan.backup)
    if checked.compatibility!='LOCAL_METADATA_MATCH_ONLY' or checked.identity_index is None:raise RestoreError('Exact unambiguous observed firmware compatibility required')
    # Backend selects by model+variant, not our index. Reject all duplicates BEFORE chip filtering.
    identities=[x for x in plan.firmware.identities if x.device_class.lower()==target.hardware_model.lower() and x.variant==ERASE_VARIANT]
    if len(identities)!=1 or identities[0].index!=checked.identity_index or identities[0].restore_behavior!='Erase':
        raise RestoreError('Backend model/variant selection ambiguous or not Erase; refuse')
    if not re.fullmatch(r'iPhone[0-9]{1,3},[0-9]{1,3}',target.product_type) or target.chip_id is None or target.chip_id<0x7000:
        raise RestoreError('Unsupported operation hardware scope')
    return checked

@dataclass
class EraseSession:
    plan: object
    backend: Backend
    mode: str
    created: float
    session_id: str = field(default_factory=lambda:uuid.uuid4().hex)
    intent: str = 'erase-restore'
    version_context: tuple = ()
    consumed: bool = False
    lock: object = field(default_factory=Lock,repr=False)

@dataclass(frozen=True)
class Consent:
    session_id: str
    binding: str
    created: float

def binding(session):
    p=session.plan
    # Binding includes private identity in-memory; only its digest is retained in consent.
    values=repr((p.firmware,p.target,p.target.identifier,p.preference,p.backup,session.backend,session.mode,session.session_id,session.intent,session.version_context))
    return hashlib.sha256(values.encode()).hexdigest()

def confirmation_text(session):
    p=session.plan
    return (('DOWNGRADE ERASE ' if session.intent=='downgrade-erase' else 'ERASE ')+p.target.product_type+' ECID '+canonical_ecid(p.target.identifier)+
        ' BUILD '+p.firmware.build_version+' SHA256 '+p.firmware.sha256+
        ' I ACCEPT IRREVERSIBLE DATA LOSS WITHOUT A BACKUP; ACTIVATION LOCK MAY REMAIN'+(' CURRENT VERSION CONTEXT '+repr(session.version_context) if session.intent=='downgrade-erase' else ''))

def consent_for(session,typed_text):
    if session.consumed:raise RestoreError('Session expired/consumed; prepare again')
    require_fresh(session.created, session.created)
    if typed_text!=confirmation_text(session):raise RestoreError('Exact separate erase acknowledgement did not match; no operation authorized')
    return Consent(session.session_id,binding(session),time.monotonic())

def gui_consent_for(session,prepared_binding,accepted=False):
    if accepted is not True or session.consumed or binding(session)!=prepared_binding:
        raise RestoreError('GUI erase confirmation missing or preparation changed; check device and firmware again')
    require_fresh(session.created,session.created)
    return Consent(session.session_id,prepared_binding,time.monotonic())

def prepare_erase(plan,cancel=None,*,probe=None,observer=None):
    checked=_eligible(plan)
    if cancel and cancel.is_set():raise RestoreError('Cancelled before execution preparation')
    validate_payload_paths(checked.firmware)
    backend=(probe or probe_backend)()
    actual,mode=(observer or observe_target)(checked.target.identifier,backend)
    if _target_tuple(actual)!=_target_tuple(checked.target):raise RestoreError('Observed target changed; discard prepared plan')
    if mode not in ('recovery','dfu'):raise RestoreError('Unsupported fresh device mode')
    return EraseSession(checked,backend,mode,time.monotonic())

def sanitized_event(text):
    # Do not attempt to redact arbitrary firmware/device/backend text by guessing.
    # Only these reviewed numeric status records leave the process reader.
    match=re.fullmatch(r'progress:\s*([0-9]{1,3})\s+([0-9]+(?:\.[0-9]+)?)',text.strip())
    if match and len(match[2])<=24:
        value=float(match[2])
        if math.isfinite(value) and 0<=value<=1:
            return 'Backend step '+match[1]+' progress '+str(round(value*100))+'%'
    if re.search(r'error|fail|unable',text,re.I):return 'Backend reports an error; raw details withheld to protect device identifiers'
    return 'Backend output received (raw text/identifiers withheld)'

def run_backend(argv,on_event,*,prelaunch):
    """REAL process path; no timeout/kill, no stdin prompt, no raw logs saved.

    Once spawned, keep draining/waiting even if Ctrl-C is pressed in the parent.
    The child has its own process group/session. Do not unplug or force-close.
    """
    last=[None,0.0]
    def emit(value):
        now=time.monotonic()
        if value==last[0] or now-last[1]<0.1:return
        last[:]=[value,now]
        try:on_event(value)
        except Exception:pass  # UI/log callback failure must not abort a flasher.
    with tempfile.TemporaryDirectory(prefix='openfonerecover-restore-') as work:
        kwargs=dict(stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                    shell=False,cwd=work)
        if os.name=='nt':kwargs['creationflags']=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'CREATE_NEW_PROCESS_GROUP',0)
        else:kwargs['start_new_session']=True
        # Explicit cache location prevents extraction beside the input IPSW.
        command=argv[:-1]+['--cache-path',work,argv[-1]]
        prelaunch()  # final guard AFTER temporary-directory/argv setup
        process=subprocess.Popen(command,**kwargs)
        buffer=b''
        while True:
            try:
                chunk=getattr(process.stdout,'read1',process.stdout.read)(1024)
                if not chunk:break
                buffer+=chunk
                while b'\n' in buffer:
                    line,buffer=buffer.split(b'\n',1);emit(sanitized_event(line[:8192].decode('utf-8','replace')))
                if len(buffer)>8192:buffer=b'';emit('Oversized backend output withheld')
            except KeyboardInterrupt:emit('Operation active: ignoring parent interrupt; keep power/USB connected and wait')
            except OSError:
                emit('Backend output read failed; waiting without killing the active operation')
                if process.poll() is not None:break
                time.sleep(0.2)
        process.stdout.close()
        while True:
            try:return process.wait()
            except KeyboardInterrupt:emit('Operation active: waiting for backend; no automatic termination')

def execute_erase(session,consent,cancel=None,on_event=None,*,runner=None,observer=None,hasher=None):
    emit=on_event or (lambda message:None)
    with session.lock:
        if session.consumed:raise RestoreError('Operation session already consumed; prepare again')
        session.consumed=True  # Any attempt consumes consent, including failed revalidation.
    if consent is None or consent.session_id!=session.session_id or consent.binding!=binding(session):raise RestoreError('Missing/stale/wrong-session consent')
    def guard():
        if consent.session_id!=session.session_id or consent.binding!=binding(session):raise RestoreError('Changed consent/session binding')
        require_fresh(session.created,consent.created)
    guard()
    if session.intent not in ('erase-restore','downgrade-erase'):raise RestoreError('Unreviewed operation intent')
    _eligible(session.plan);guard()
    emit('Revalidating full firmware metadata/hash; no device change yet');guard()
    validate_prepared(session.plan,cancel);guard()
    validate_payload_paths(session.plan.firmware);guard()
    hash_fn=hasher or file_hash
    if hash_fn(session.backend.path)!=session.backend.sha256:raise RestoreError('Installed tools changed; discard consent and prepare again')
    guard()
    if hash_fn(session.backend.query_path)!=session.backend.query_sha256:raise RestoreError('Installed tools changed; discard consent and prepare again')
    guard()
    for name,digest in session.backend.native_files:
        if hash_fn(Path(session.backend.native_directory)/name)!=digest:raise RestoreError('Native DLL/tool changed; consent invalidated')
        guard()
    actual,mode=(observer or observe_target)(session.plan.target.identifier,session.backend)
    guard()
    if _target_tuple(actual)!=_target_tuple(session.plan.target) or mode!=session.mode:raise RestoreError('Fresh target/mode differs; consent invalidated')
    if cancel and cancel.is_set():raise RestoreError('Cancelled before process launch')
    p=session.plan
    if Path(p.firmware.path).is_symlink() or _stamp(Path(p.firmware.path).stat())!=p.firmware.stamp:
        raise RestoreError('Firmware changed after full hash check; discard consent')
    argv=[session.backend.path,'--ecid',canonical_ecid(p.target.identifier),'--erase','--variant',ERASE_VARIANT,
          '--no-input','--plain-progress','--logfile','NONE',p.firmware.path]
    # This is the irreversible boundary. No cancellation/timeout/automatic kill after this state.
    emit('ACTIVE ERASE: do not disconnect power/USB or force-close; automatic cancellation disabled')
    events=deque(maxlen=100)
    def event(message):
        events.append(message)
        try:emit(message)
        except Exception:pass
    guard()  # also covers slow UI callbacks immediately before a mock/custom runner
    code=runner(argv,event) if runner is not None else run_backend(argv,event,prelaunch=guard)
    return {'status':'BACKEND_COMPLETED' if code==0 else 'BACKEND_FAILED','returncode':code,
        'operation':session.intent,'version_context':dict(session.version_context),'device_changes_attempted':True,'phone_usability':'NOT VERIFIED',
        'activation_lock':'MAY REMAIN','signing':'Handled by upstream normal Apple authorization, not independently verified by this app',
        'events':list(events),'notice':'Exit 0 means backend completion only, not guaranteed repair, activation or data recovery'}


def validate_payload_paths(report):
    """No extraction: reject manifest-controlled traversal before a native backend sees it.

    This is NOT payload signature/CRC validation. TSS + device secure boot remain
    upstream responsibilities. All Path values must reference safe existing ZIP files.
    """
    from .firmware import _plist,MAX_MANIFEST,_central_bound
    with open(report.path,'rb') as stream:
        _central_bound(stream,Path(report.path).stat().st_size)
        with zipfile.ZipFile(stream) as archive:
            info=archive.getinfo('BuildManifest.plist')
            if info.file_size>MAX_MANIFEST:raise RestoreError('Oversized execution manifest')
            with archive.open(info) as handle:data=handle.read(MAX_MANIFEST+1)
            if len(data)>MAX_MANIFEST:raise RestoreError('Oversized execution manifest')
            manifest=_plist(data,None)
            names={x.filename for x in archive.infolist() if not x.is_dir()}
            identities=manifest.get('BuildIdentities',[])
            for identity in identities:
                components=identity.get('Manifest')
                if not isinstance(components,dict) or not isinstance(components.get('OS'),dict):
                    raise RestoreError('Executable IPSW requires component Manifest/OS; metadata-only fixtures cannot execute')
            todo=[manifest];count=0
            while todo:
                value=todo.pop();count+=1
                if count>500000:raise RestoreError('Execution manifest structure exceeds bound')
                if isinstance(value,dict):
                    for key,item in value.items():
                        if key=='Path':
                            if not isinstance(item,str) or not item or len(item)>1024 or item not in names or item.startswith('/') or ':' in item or '\\' in item or any(x in ('','..','.') for x in item.split('/')):
                                raise RestoreError('Manifest payload path unsafe/missing; no extraction or operation performed')
                        todo.append(item)
                elif isinstance(value,list):todo.extend(value)
