"""Minimized read-only metadata presentation; never equates fields with unlock state."""
from __future__ import annotations
import re
SAFE_FIELDS = {'ProductType','ProductVersion','BuildVersion','HardwareModel','HardwarePlatform',
    'DeviceClass','CPUArchitecture','ModelNumber','RegionInfo','DeviceColor','DeviceEnclosureColor',
    'BoardId','ChipID','ApChipID','ApBoardID','TelephonyCapability','BasebandVersion',
    'BatteryCurrentCapacity','BatteryIsCharging','BatteryIsFullyCharged','ActivationState'}
SENSITIVE = re.compile(r'serial|imei|imsi|udid|ecid|address|phone|account|token|password|nonce|certificate|key|snum|iccid|eid',re.I)

def sanitize_metadata(info):
    if not isinstance(info,dict):raise ValueError('Expected metadata dictionary')
    if len(info)>256:raise ValueError('Too many device metadata fields')
    result={}
    for key,value in info.items():
        if not isinstance(key,str) or len(key)>80 or any(ord(c)<32 for c in key):
            raise ValueError('Malformed device metadata key')
        if SENSITIVE.search(key):result[key]='[REDACTED: sensitive identifier/value]'
        elif key not in SAFE_FIELDS:result[key]='[not displayed: unreviewed field]'
        elif isinstance(value,(bool,int,float)):result[key]=value
        elif isinstance(value,str):result[key]=''.join(c for c in value if ord(c)>=32 and ord(c)!=127)[:300]
        else:result[key]='[complex/binary value omitted]'
    return result

def device_summary(row):
    lines=[row.get('label','Apple USB candidate (model unavailable)'),
        'Source: '+row.get('backend','unknown'),
        'iOS: '+(row.get('ios_version') or 'unknown'),
        'Build: '+(row.get('build_version') or 'unknown'),
        'Hardware model: '+(row.get('hardware_model') or 'unknown'),
        'Identity access: '+row.get('identity_status','unknown'),
        'USB/driver state: '+row.get('usb_status','unknown'),
        'Lock/trust/protected-data access: NOT inferred',row.get('detail','')]
    return '\n'.join(lines)


MODEL_SOURCE='https://github.com/libimobiledevice/libirecovery/blob/3301fe7d834a485b368cd7edf20f7535d6d598b4/src/libirecovery.c#L234'
# Factual mapping checked against the pinned upstream registry; not identifier parsing.
FRIENDLY_MODELS={'iPhone17,2':'iPhone 16 Pro Max'}
def friendly_model(product):
    return FRIENDLY_MODELS.get(product,('Apple device ['+product+']; friendly model unknown') if product else 'Apple device; model unknown')
