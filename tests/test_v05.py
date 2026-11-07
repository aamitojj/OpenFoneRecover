import unittest,json,plistlib
from unittest.mock import patch
from openfonerecover.device_details import sanitize_metadata,device_summary
from openfonerecover.no_backup import scan_no_backup
from openfonerecover.devices import native_discover
from types import SimpleNamespace

class MetadataTests(unittest.TestCase):
    def test_private_and_unknown_redacted(self):
        data=sanitize_metadata({'SerialNumber':'SECRET','WiFiAddress':'SECRET','NewField':'SECRET','BuildVersion':'99A1','BatteryIsCharging':False})
        self.assertNotIn('SECRET',json.dumps(data));self.assertEqual(data['BuildVersion'],'99A1');self.assertFalse(data['BatteryIsCharging'])
    def test_complex_not_recursed(self):
        x={};x['self']=x
        self.assertIn('omitted',sanitize_metadata({'HardwarePlatform':x})['HardwarePlatform'])
    def test_bounds_and_keys(self):
        for data in ({str(i):i for i in range(300)},{'bad\nkey':'x'},['wrong']):
            with self.assertRaises(ValueError):sanitize_metadata(data)
    def test_no_invented_values(self):
        self.assertEqual(sanitize_metadata({}),{})
        self.assertIn('unknown',device_summary({}))
    def test_backend_expanded_metadata(self):
        xml=plistlib.dumps({'ProductType':'SyntheticPhone99,1','ProductVersion':'99.0','BuildVersion':'99A1','HardwareModel':'syntheticap','SerialNumber':'SECRET'}).decode()
        result=lambda text:SimpleNamespace(stdout=text,stderr='',returncode=0)
        with patch('openfonerecover.devices.shutil.which',side_effect=['id','info']),patch('openfonerecover.devices._run',side_effect=[result('01234567'),result(xml)]):
            row=native_discover()['devices'][0]
        self.assertEqual(row['build_version'],'99A1');self.assertEqual(row['hardware_model'],'syntheticap');self.assertNotIn('SECRET',json.dumps(row))
    def test_scan_calls_only_readonly_adapters(self):
        normal={'status':'no_devices','devices':[],'detail':'mock'};recovery={'status':'missing_dependency','observation':None}
        with patch('openfonerecover.no_backup.discover',return_value=normal),patch('openfonerecover.no_backup.query_recovery',return_value=recovery),patch('subprocess.Popen') as runner:
            report=scan_no_backup();runner.assert_not_called()
        self.assertFalse(report['backup_required']);self.assertFalse(report['device_changes_performed']);self.assertEqual(report['lock_status'],'UNKNOWN')
