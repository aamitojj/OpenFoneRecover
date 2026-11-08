"""Optional read-only libirecovery query adapter; never changes USB/device mode."""
from __future__ import annotations
import re
import shutil
from .runtime import optional_tool
import subprocess
from .devices import _run

MAX_QUERY = 16384
_FIELDS = {'MODE', 'PRODUCT', 'MODEL', 'NAME', 'CPID', 'BDID', 'ECID'}
_MODES = {'recovery': 'recovery', 'dfu': 'dfu', 'port dfu': 'port_dfu',
          'wtf': 'wtf', 'unknown': 'unknown'}


def parse_query(text: str) -> dict:
    if not isinstance(text, str) or len(text.encode('utf-8')) > MAX_QUERY or len(text.splitlines()) > 128:
        raise ValueError('Recovery query response exceeds supported bounds')
    fields = {}
    for line in text.splitlines():
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        key, value = key.strip(), value.strip()
        if key not in _FIELDS:
            continue  # Do not expose serials, IMEI, nonces or exploit-state fields.
        if key in fields:
            raise ValueError('Duplicate recovery field: ' + key)
        if not value or len(value) > 160 or any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ValueError('Malformed recovery field: ' + key)
        if key in ('CPID', 'BDID', 'ECID') and not re.fullmatch(r'(?:0x)?[0-9a-fA-F]{1,16}', value):
            raise ValueError('Malformed hexadecimal recovery identifier')
        if key in ('PRODUCT', 'MODEL') and not re.fullmatch(r'[A-Za-z0-9,._-]{1,80}', value):
            raise ValueError('Malformed recovery model identifier')
        fields[key] = value
    if 'MODE' not in fields:
        raise ValueError('Recovery query lacks an explicit MODE field; no mode inferred')
    return {'mode': _MODES.get(fields['MODE'].lower(), 'unknown'), 'reported_mode': fields['MODE'],
            'product_type': fields.get('PRODUCT', ''), 'hardware_model': fields.get('MODEL', ''),
            'registry_display_name': fields.get('NAME', ''), 'chip_id': fields.get('CPID', ''),
            'board_id': fields.get('BDID', ''), 'ecid': fields.get('ECID', ''),
            'identifier_notice': 'ECID, board/chip IDs and hardware model are not UDID or iOS version',
            'identity_provenance': 'Returned by installed libirecovery; product/name mappings use its version-dependent registry',
            'ios_version': None, 'lock_status': 'unknown', 'lock_status_verified': False,
            'notice': 'Recovery/DFU mode does not reveal passcode, Activation Lock, carrier or MDM state'}


def _failure(status, code, category, detail):
    return {'status':status,'observation':None,'returncode':code,
            'category':category,'detail':detail,'device_changes_performed':False}

def query_recovery(cancel=None) -> dict:
    binary = optional_tool('irecovery')
    if binary is None:
        return _failure('missing_dependency',None,'TOOL_MISSING',
            'Recovery query: bundled irecovery unavailable or source tool missing. Reinstall the matching complete app; damaged bundles do not use PATH fallback.')
    if cancel and cancel.is_set():
        return _failure('cancelled',None,'CANCELLED','Recovery query not started')
    try:
        result = _run([binary, '-q'], timeout=12)
        if result.returncode:
            message = (result.stderr or result.stdout).lower()
            unsigned=result.returncode & 0xffffffff
            if unsigned in (0xc0000135,0xc000007b,0xc0000142):
                return _failure('error',result.returncode,'NATIVE_RUNTIME_LOAD_FAILED','Recovery native runtime/DLL could not load (Windows status '+hex(unsigned)+'). Reinstall the matching complete bundle; do not replace USB drivers.')
            if 'access denied' in message or 'permission' in message:
                category='USB_ACCESS_FAILED';detail='Recovery USB interface access was denied; exact driver/ownership cause unknown.'
            elif any(word in message for word in ('connect','device','usb')):
                category='RECOVERY_INTERFACE_UNAVAILABLE';detail='Recovery interface could not be opened. Windows USB visibility is separate from compatible Apple Recovery SetupAPI access.'
            else:category='BACKEND_FAILED';detail='Recovery backend returned a failure; raw output withheld to protect identifiers.'
            return _failure('not_accessible' if category!='BACKEND_FAILED' else 'error',result.returncode,category,detail+' No lock diagnosis or restore performed.')
        try:observation=parse_query(result.stdout)
        except ValueError:
            return _failure('error',0,'QUERY_PARSE_FAILED','Recovery query returned unrecognized/malformed metadata; no identity guessed. Raw fields withheld.')
        return {'status':'ok','observation':observation,'returncode':0,'category':'RECOVERY_OBSERVED',
                'detail':'Read-only Recovery/DFU observation; no reboot, pairing, erase or restore',
                'device_changes_performed':False}
    except subprocess.TimeoutExpired:
        return _failure('error',None,'QUERY_TIMEOUT','Recovery read-only query exceeded 12 seconds; no device absence or lock diagnosis inferred.')
    except UnicodeError:
        return _failure('error',None,'QUERY_ENCODING_FAILED','Recovery query output encoding was not recognized; raw identifiers withheld.')
    except OSError as exc:
        return _failure('error',None,'NATIVE_LAUNCH_FAILED','Recovery tool could not launch (OS error '+str(getattr(exc,'winerror',None) or exc.errno or 'unknown')+'); verify complete app/native runtime.')
    except ValueError:
        return _failure('error',None,'QUERY_OUTPUT_LIMIT','Recovery query exceeded supported output bounds.')
