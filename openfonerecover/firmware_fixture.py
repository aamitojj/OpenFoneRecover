"""Deterministic SYNTHETIC firmware metadata, never bootable or official IPSW."""
from pathlib import Path
import plistlib
import zipfile

def synthetic_manifest():
    return {'ProductVersion':'99.0','ProductBuildVersion':'99A001',
        'SupportedProductTypes':['SyntheticPhone99,1'],
        'BuildIdentities':[{'ApChipID':'0x1234','ApBoardID':'0x02','Info':{
            'DeviceClass':'syntheticap','Variant':variant,'RestoreBehavior':behavior}}
            for variant,behavior in [('Customer Upgrade Install (IPSW)','Update'),('Customer Erase Install (IPSW)','Erase')]]}

def create_firmware_fixture(path):
    p=Path(path)
    with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in [('BuildManifest.plist',plistlib.dumps(synthetic_manifest(),sort_keys=True)),('SYNTHETIC-NOT-FIRMWARE.txt',b'SYNTHETIC TEST DATA ONLY. No bootable firmware components. Never restore this archive.\n')]:
            info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,data)
    return p
