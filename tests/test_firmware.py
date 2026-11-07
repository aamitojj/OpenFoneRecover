import copy
from dataclasses import FrozenInstanceError, replace
import hashlib
import io
import json
import os
from pathlib import Path
import plistlib
import stat
import struct
from threading import Event
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile
from openfonerecover.firmware import (DeviceIdentity,FirmwareError,FirmwareCancelled,inspect_ipsw,
    prepare_recovery,validate_prepared,execute_recovery,number)
from openfonerecover.firmware_fixture import synthetic_manifest,create_firmware_fixture
from openfonerecover.cli import main
from contextlib import redirect_stdout, redirect_stderr

class FirmwareTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/'synthetic.ipsw'
        create_firmware_fixture(self.path)
    def write(self,manifest=None,data=None,entries=None):
        with zipfile.ZipFile(self.path,'w',zipfile.ZIP_DEFLATED) as z:
            if entries is not None:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore',UserWarning)
                    for name,value in entries:
                        if isinstance(name,str) and '\\' in name:
                            # ZipInfo normalizes OS separators on Windows; build a real hostile raw name.
                            raw=zipfile.ZipInfo('placeholder');raw.filename=name;raw.orig_filename=name;name=raw
                        z.writestr(name,value)
            else:z.writestr('BuildManifest.plist',data if data is not None else plistlib.dumps(manifest or synthetic_manifest()))
    def observed(self,**kwargs):
        values=dict(product_type='SyntheticPhone99,1',hardware_model='syntheticap',chip_id=0x1234,board_id=2,source='observed-libirecovery',identifier='PRIVATE-EXAMPLE',identifier_kind='ECID')
        values.update(kwargs);return DeviceIdentity(**values)
    def plan(self,target=None,**kwargs):return prepare_recovery(inspect_ipsw(self.path),target or self.observed(),**kwargs)
    def test_valid_hash_summary_readonly(self):
        before=self.path.read_bytes();st=self.path.stat()
        report=inspect_ipsw(self.path)
        self.assertEqual(report.sha256,hashlib.sha256(before).hexdigest())
        self.assertEqual(report.product_version,'99.0');self.assertEqual(len(report.identities),2)
        self.assertEqual(report.identities[0].chip_id,0x1234)
        self.assertEqual(self.path.read_bytes(),before);self.assertEqual(self.path.stat().st_mtime_ns,st.st_mtime_ns)
        self.assertIn('UNKNOWN',report.authenticity);self.assertIn('NOT VERIFIED',report.payload_validation)
    def test_fixture_deterministic(self):
        other=self.root/'copy.ipsw';create_firmware_fixture(other)
        self.assertEqual(self.path.read_bytes(),other.read_bytes())
        with self.assertRaises(FileExistsError):create_firmware_fixture(other)
    def test_binary_plist(self):
        self.write(data=plistlib.dumps(synthetic_manifest(),fmt=plistlib.FMT_BINARY))
        self.assertEqual(inspect_ipsw(self.path).supported_products,('SyntheticPhone99,1',))
    def test_missing_manifest(self):
        self.write(entries=[('README.txt',b'not firmware')])
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_corrupt_archive(self):
        self.path.write_bytes(b'not a ZIP')
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_malformed_plist(self):
        for data in (b'garbage',b'<plist><dict>',plistlib.dumps(['not a dict'])):
            with self.subTest(data=data):
                self.write(data=data)
                with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_duplicate_and_case_alias_manifest(self):
        data=plistlib.dumps(synthetic_manifest())
        for name in ('BuildManifest.plist','buildmanifest.plist','sub/BuildManifest.plist'):
            self.write(entries=[('BuildManifest.plist',data),(name,data)])
            with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_nonroot_manifest(self):
        self.write(entries=[('folder/BuildManifest.plist',plistlib.dumps(synthetic_manifest()))])
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_oversize_metadata(self):
        self.write(data=b'x'*2048)
        with patch('openfonerecover.firmware.MAX_MANIFEST',1024), self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_directory_count_before_zipfile(self):
        with patch('openfonerecover.firmware.MAX_MEMBERS',1),patch('openfonerecover.firmware.zipfile.ZipFile') as constructor:
            with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
            constructor.assert_not_called()
    def test_directory_size_bound(self):
        with patch('openfonerecover.firmware.MAX_CENTRAL',1),self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_unsafe_members(self):
        for bad in ('../outside','/absolute','C:/file','a\\b','a//b','a/./b','a/../b'):
            self.write(entries=[('BuildManifest.plist',plistlib.dumps(synthetic_manifest())),(bad,b'x')])
            with self.subTest(bad=bad),self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_symlink_member(self):
        info=zipfile.ZipInfo('link');info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
        self.write(entries=[('BuildManifest.plist',plistlib.dumps(synthetic_manifest())),(info,b'/etc/passwd')])
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_source_symlink(self):
        p=self.root/'link.ipsw';p.symlink_to(self.path)
        with self.assertRaises(FirmwareError):inspect_ipsw(p)
    def test_encrypted_flag(self):
        data=bytearray(self.path.read_bytes());offset=0
        while True:
            index=data.find(b'PK\x01\x02',offset)
            if index<0:break
            flags=struct.unpack_from('<H',data,index+8)[0];struct.pack_into('<H',data,index+8,flags|1);offset=index+4
        self.path.write_bytes(data)
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_duplicate_plist_key(self):
        data=plistlib.dumps(synthetic_manifest()).replace(b'<key>ProductVersion</key>',b'<key>ProductVersion</key><string>99.0</string><key>ProductVersion</key>')
        self.write(data=data)
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_xml_entities(self):
        data=b'<?xml version="1.0"?><!DOCTYPE plist [<!ENTITY x "boom">]><plist><dict/></plist>'
        self.write(data=data)
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_malformed_identifier_and_versions(self):
        for key,value in [('SupportedProductTypes',['iPhone/../../']),('ProductVersion','not-a-version'),('ProductBuildVersion','<script>'),('BuildIdentities',[])]:
            m=synthetic_manifest();m[key]=value;self.write(manifest=m)
            with self.subTest(key=key),self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_missing_board_allowed_but_incomplete(self):
        m=synthetic_manifest()
        for row in m['BuildIdentities']:row.pop('ApBoardID')
        self.write(manifest=m)
        self.assertEqual(self.plan().compatibility,'INCOMPLETE')
    def test_bad_hardware_values(self):
        for value in (True,-1,'nothex','0xZZ','0x10000000000000000'):
            m=synthetic_manifest();m['BuildIdentities'][0]['ApChipID']=value;self.write(manifest=m)
            with self.subTest(value=value),self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_cancel_before_and_during_hash(self):
        cancel=Event();cancel.set()
        with self.assertRaises(FirmwareCancelled):inspect_ipsw(self.path,cancel)
        cancel.clear()
        with self.assertRaises(FirmwareCancelled):inspect_ipsw(self.path,cancel,lambda *args:cancel.set())
    def test_hash_progress_large_safe_chunks(self):
        progress=[]
        with patch('openfonerecover.firmware.CHUNK',128):report=inspect_ipsw(self.path,progress=lambda d,t:progress.append((d,t)))
        self.assertGreater(len(progress),1);self.assertEqual(progress[-1],(report.stamp.size,report.stamp.size))
    def test_file_mutation_during_hash(self):
        changed=[]
        def progress(*args):
            if not changed:
                changed.append(True)
                with self.path.open('ab') as stream:stream.write(b'tampered')
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path,progress=progress)
    def test_keep_default_and_no_actions(self):
        with patch('subprocess.run') as runner:
            plan=self.plan();self.assertEqual(plan.preference,'keep');self.assertEqual(plan.execution,'BLOCKED')
            self.assertFalse(plan.summary()['device_actions_performed']);runner.assert_not_called()
    def test_observed_match_not_ready(self):
        plan=self.plan();self.assertEqual(plan.compatibility,'LOCAL_METADATA_MATCH_ONLY')
        self.assertEqual(plan.signing,'UNKNOWN');self.assertEqual(plan.lock_status,'UNKNOWN')
    def test_manual_never_observed_match(self):
        self.assertEqual(self.plan(self.observed(source='user-entered')).compatibility,'INCOMPLETE')
    def test_unknown_generic_incomplete(self):
        self.assertEqual(self.plan(DeviceIdentity()).compatibility,'INCOMPLETE')
    def test_product_mismatch(self):
        self.assertEqual(self.plan(self.observed(product_type='iPhone99,9')).compatibility,'INCOMPATIBLE')
    def test_each_board_mismatch(self):
        for change in ({'hardware_model':'otherap'},{'chip_id':99},{'board_id':99}):
            self.assertEqual(self.plan(self.observed(**change)).compatibility,'INCOMPATIBLE')
    def test_ambiguous_identity(self):
        m=synthetic_manifest();m['BuildIdentities'].append(copy.deepcopy(m['BuildIdentities'][0]));self.write(manifest=m)
        plan=self.plan();self.assertEqual(plan.compatibility,'INCOMPLETE');self.assertIn('ambiguous',' '.join(plan.reasons))
    def test_keep_no_erase_fallback(self):
        m=synthetic_manifest();m['BuildIdentities']=m['BuildIdentities'][1:];self.write(manifest=m)
        self.assertEqual(self.plan().compatibility,'INCOMPLETE')
        self.assertEqual(self.plan(preference='erase').compatibility,'LOCAL_METADATA_MATCH_ONLY')
    def test_mismatched_restore_behavior(self):
        m=synthetic_manifest();m['BuildIdentities'][0]['Info']['RestoreBehavior']='Erase';self.write(manifest=m)
        self.assertEqual(self.plan().compatibility,'INCOMPLETE')
    def test_erase_not_consent_and_no_backup_warning(self):
        plan=self.plan(preference='erase',backup='no')
        self.assertEqual(plan.execution,'BLOCKED');self.assertIn('NOT REQUESTED',plan.consent)
        self.assertIn('STOP',' '.join(plan.reasons))
    def test_no_sensitive_identifier_in_summary(self):
        self.assertNotIn('PRIVATE-EXAMPLE',json.dumps(self.plan().summary()))
    def test_plan_immutable(self):
        with self.assertRaises(FrozenInstanceError):self.plan().preference='erase'
    def test_revalidate_unchanged(self):
        self.assertEqual(validate_prepared(self.plan())['execution'],'BLOCKED')
    def test_tamper_after_plan(self):
        plan=self.plan();self.path.write_bytes(self.path.read_bytes()+b'changed')
        with self.assertRaises(FirmwareError):validate_prepared(plan)
    def test_mtime_after_plan(self):
        plan=self.plan();os.utime(self.path,ns=(self.path.stat().st_atime_ns,self.path.stat().st_mtime_ns+1000000))
        with self.assertRaises(FirmwareError):validate_prepared(plan)
    def test_version_context_unknown_match_and_downgrade(self):
        self.assertIn('UNKNOWN',' '.join(self.plan().reasons))
        self.assertEqual(self.plan(self.observed(current_version='99.0')).compatibility,'LOCAL_METADATA_MATCH_ONLY')
        self.assertIn('downgrade',' '.join(self.plan(self.observed(current_version='100.0')).reasons))
    def test_invalid_context_and_numbers(self):
        for value in (True,'12ab',-1,2**65):
            with self.assertRaises(FirmwareError):number(value)
        with self.assertRaises(FirmwareError):self.plan(preference='anything')
        with self.assertRaises(FirmwareError):self.plan(backup='maybe')
    def test_execute_always_blocked(self):
        for preference in ('keep','erase'):
            with patch('subprocess.run') as runner,self.assertRaises(FirmwareError):execute_recovery(self.plan(preference=preference),confirmed=True)
            runner.assert_not_called()
    def test_cli_inspect_prepare_execute(self):
        with patch('subprocess.run') as runner:
            for args in (['firmware-inspect',str(self.path)],['recovery-prepare',str(self.path),'--product','SyntheticPhone99,1','--board','syntheticap','--chip-id','0x1234','--board-id','2']):
                output=io.StringIO()
                with redirect_stdout(output):self.assertEqual(main(args),0)
                result=json.loads(output.getvalue())
                self.assertNotIn('ready',result.get('compatibility','').lower())
            with redirect_stderr(io.StringIO()):self.assertEqual(main(['recovery-execute']),2)
            runner.assert_not_called()
    def test_zip64_directory_supported(self):
        data=self.path.read_bytes();eocd=data.rfind(b'PK\x05\x06')
        _,disk,cd_disk,local_n,total_n,cd_size,cd_offset,comment=struct.unpack('<4s4H2IH',data[eocd:eocd+22])
        record=struct.pack('<4sQ2H2I4Q',b'PK\x06\x06',44,45,45,0,0,local_n,total_n,cd_size,cd_offset)
        locator=struct.pack('<4sIQI',b'PK\x06\x07',0,eocd,1)
        self.path.write_bytes(data[:eocd]+record+locator+data[eocd:])
        self.assertEqual(inspect_ipsw(self.path).product_version,'99.0')
    def test_corrupt_manifest_crc(self):
        self.write(data=plistlib.dumps(synthetic_manifest()))
        data=bytearray(self.path.read_bytes());central=data.find(b'PK\x01\x02')
        struct.pack_into('<I',data,central+16,123)
        self.path.write_bytes(data)
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_xml_depth_bound(self):
        self.write(data=b'<plist>'+b'<array>'*70+b'<string>x</string>'+b'</array>'*70+b'</plist>')
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_binary_alias_offsets_rejected(self):
        data=bytearray(plistlib.dumps(synthetic_manifest(),fmt=plistlib.FMT_BINARY))
        width,ref,count,root,table=struct.unpack('>6xBBQQQ',data[-32:])
        data[table+width:table+2*width]=data[table:table+width]
        self.write(data=data)
        with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
    def test_misleading_directory_count_rejected_before_allocation(self):
        data=bytearray(self.path.read_bytes());eocd=data.rfind(b'PK\x05\x06')
        struct.pack_into('<HH',data,eocd+8,1,1);self.path.write_bytes(data)
        with patch('openfonerecover.firmware.zipfile.ZipFile') as constructor:
            with self.assertRaises(FirmwareError):inspect_ipsw(self.path)
            constructor.assert_not_called()
    def test_hash_change_with_restored_mtime_detected(self):
        plan=self.plan();data=bytearray(self.path.read_bytes())
        # Change only the ignored archive comment field: still a parseable ZIP.
        data.extend(b'x');eocd=data.rfind(b'PK\x05\x06');struct.pack_into('<H',data,eocd+20,1)
        self.path.write_bytes(data);os.utime(self.path,ns=(self.path.stat().st_atime_ns,plan.firmware.stamp.mtime_ns))
        with self.assertRaises(FirmwareError):validate_prepared(plan)
    def test_hash_binding_not_only_stat_comparison(self):
        plan=self.plan();data=bytearray(self.path.read_bytes())
        with zipfile.ZipFile(self.path) as z:
            item=z.getinfo('SYNTHETIC-NOT-FIRMWARE.txt');offset=item.header_offset
        n,extra=struct.unpack_from('<HH',data,offset+26);payload=offset+30+n+extra
        data[payload]^=1;self.path.write_bytes(data)
        # Simulate unchanged/coarse timestamps: digest, not stat alone, must bind.
        with patch('openfonerecover.firmware._stamp',return_value=plan.firmware.stamp),self.assertRaises(FirmwareError):validate_prepared(plan)
    def test_padded_equal_versions_are_not_downgrade(self):
        self.assertNotIn('downgrade/data-loss risk',' '.join(self.plan(self.observed(current_version='99.0.0')).reasons))
    def test_inspection_and_preflight_have_no_network_or_process_calls(self):
        with patch('socket.socket',side_effect=AssertionError('network forbidden')),patch('urllib.request.urlopen',side_effect=AssertionError('network forbidden')),patch('subprocess.Popen',side_effect=AssertionError('process forbidden')):
            plan=self.plan()
            self.assertEqual(validate_prepared(plan)['execution'],'BLOCKED')
