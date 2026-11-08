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


def query_recovery(cancel=None) -> dict:
    binary = optional_tool('irecovery')
    if binary is None:
        return {'status': 'missing_dependency', 'observation': None,
                'detail': 'Optional trusted libirecovery irecovery is not installed/on PATH',
                'device_changes_performed': False}
    if cancel and cancel.is_set():
        return {'status': 'cancelled', 'observation': None, 'detail': 'Query not started', 'device_changes_performed': False}
    try:
        result = _run([binary, '-q'], timeout=12)
        if result.returncode:
            message = (result.stderr or result.stdout).strip()
            # Connection failure cannot distinguish no hardware from driver/access/conflict.
            status = 'not_accessible' if any(word in message.lower() for word in ('connect', 'device', 'access', 'usb')) else 'error'
            return {'status': status, 'observation': None,
                    'detail': 'Read-only query failed; device absence, driver, permissions or USB ownership may be involved. No lock diagnosis inferred.',
                    'device_changes_performed': False}
        return {'status': 'ok', 'observation': parse_query(result.stdout),
                'detail': 'Query only; no mode switch, reboot, upload, shell, pairing, erase or restore',
                'device_changes_performed': False}
    except (OSError, subprocess.TimeoutExpired, ValueError, UnicodeError) as exc:
        return {'status': 'error', 'observation': None, 'detail': type(exc).__name__ + ': ' + str(exc)[:400],
                'device_changes_performed': False}
