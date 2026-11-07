import json
import plistlib
import subprocess
import unittest
from unittest.mock import patch
from threading import Event
from types import SimpleNamespace
from openfonerecover.devices import native_discover, parse_pnp, windows_pnp, discover, PNP_SCRIPT

ID = '00008030-0011223344556677'

def result(stdout='', code=0, stderr=''):
    return SimpleNamespace(stdout=stdout, returncode=code, stderr=stderr)


class DeviceTests(unittest.TestCase):
    def test_actual_identity_only_from_plist(self):
        xml=plistlib.dumps({'ProductType':'iPhone15,3','ProductVersion':'17.4','DeviceName':'Owner phone'}).decode()
        with patch('openfonerecover.devices.shutil.which', side_effect=['id.exe','info.exe']), patch(
            'openfonerecover.devices._run', side_effect=[result(ID+'\n'),result(xml)]) as run:
            data=native_discover()
        self.assertEqual(data['devices'][0]['product_type'],'iPhone15,3')
        self.assertEqual(data['devices'][0]['label'],'iPhone15,3')
        self.assertEqual(run.call_args_list[1].args[0],['info.exe','-u',ID,'-s','-x'])

    def test_missing_identity_tool_keeps_generic(self):
        with patch('openfonerecover.devices.shutil.which',side_effect=['id.exe',None]),patch(
            'openfonerecover.devices._run',return_value=result(ID)):
            row=native_discover()['devices'][0]
        self.assertEqual(row['product_type'],'')
        self.assertIn('unavailable',row['label'])
        self.assertEqual(row['identifier_kind'],'UDID')

    def test_locked_or_untrusted_not_faked(self):
        with patch('openfonerecover.devices.shutil.which',side_effect=['id','info']),patch(
            'openfonerecover.devices._run',side_effect=[result(ID),result(code=1,stderr='PairingDialogResponsePending')]):
            row=native_discover()['devices'][0]
        self.assertEqual(row['identity_status'],'unavailable')
        self.assertEqual(row['product_type'],'')
        self.assertIn('untrusted',row['detail'])

    def test_malformed_plist_is_per_device_error(self):
        with patch('openfonerecover.devices.shutil.which',side_effect=['id','info']),patch(
            'openfonerecover.devices._run',side_effect=[result(ID),result('not xml')]):
            row=native_discover()['devices'][0]
        self.assertEqual(row['identity_status'],'unavailable')
        self.assertIn('backend error',row['detail'])

    def test_ipad_never_guessed_as_iphone(self):
        xml=plistlib.dumps({'ProductType':'iPad14,1'}).decode()
        with patch('openfonerecover.devices.shutil.which',side_effect=['id','info']),patch(
            'openfonerecover.devices._run',side_effect=[result(ID),result(xml)]):
            row=native_discover()['devices'][0]
        self.assertEqual(row['label'],'iPad14,1')

    def test_unknown_model_preserved(self):
        xml=plistlib.dumps({'ProductType':'FutureDevice99,9'}).decode()
        with patch('openfonerecover.devices.shutil.which',side_effect=['id','info']),patch(
            'openfonerecover.devices._run',side_effect=[result(ID),result(xml)]):
            row=native_discover()['devices'][0]
        self.assertEqual(row['label'],'FutureDevice99,9')

    def test_malformed_ids_cannot_be_subprocess_options(self):
        for text in ('--danger', 'a;bad', ID+'\n'+('--other')):
            with self.subTest(text=text),patch('openfonerecover.devices.shutil.which',return_value='id'),patch(
                'openfonerecover.devices._run',return_value=result(text)):
                self.assertEqual(native_discover()['status'],'error')

    def test_timeout(self):
        with patch('openfonerecover.devices.shutil.which',return_value='id'),patch(
            'openfonerecover.devices._run',side_effect=subprocess.TimeoutExpired('id',12)):
            self.assertEqual(native_discover()['status'],'error')

    def test_cancel_between_identity_queries(self):
        cancel=Event();cancel.set()
        with patch('openfonerecover.devices.shutil.which',return_value='id'),patch(
            'openfonerecover.devices._run',return_value=result(ID)) as run:
            self.assertEqual(native_discover(cancel)['devices'],[])
            self.assertEqual(run.call_count,1)

    def test_pnp_filters_nonapple_and_preserves_generic(self):
        text=json.dumps([{'Status':'OK','InstanceId':r'USB\VID_05AC&PID_12A8\SERIAL','FriendlyName':'Apple iPhone'},
                         {'Status':'OK','InstanceId':r'USB\VID_1234&PID_1234\OTHER','FriendlyName':'iPhone'}])
        rows=parse_pnp(text)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['product_type'],'')
        self.assertEqual(rows[0]['label'],'Apple USB device (model unavailable)')
        self.assertIn('not a model',rows[0]['identifier_kind'])

    def test_pnp_singleton_empty_and_duplicates(self):
        row={'InstanceId':r'USB\VID_05AC&PID_1227\X','Status':'OK'}
        self.assertEqual(len(parse_pnp(json.dumps(row))),1)
        self.assertEqual(len(parse_pnp(json.dumps([row,row]))),1)
        self.assertEqual(parse_pnp('null'),[])
        self.assertEqual(parse_pnp('[]'),[])

    def test_pnp_bad_json(self):
        for text in ('bad','42','[null]','"text"'):
            with self.subTest(text=text),self.assertRaises(ValueError):parse_pnp(text)

    def test_pnp_driver_issue_not_no_device(self):
        text=json.dumps([{'InstanceId':r'USB\VID_05AC&PID_12A8\X','Status':'Error'}])
        with patch('openfonerecover.devices._run',return_value=result(text)):
            self.assertEqual(windows_pnp()['status'],'driver_or_device_issue')

    def test_pnp_error_not_no_device(self):
        with patch('openfonerecover.devices._run',return_value=result(code=1,stderr='Get-PnpDevice unavailable')):
            self.assertEqual(windows_pnp()['status'],'error')
        with patch('openfonerecover.devices._run',side_effect=OSError('missing PowerShell')):
            self.assertEqual(windows_pnp()['status'],'error')

    def test_pnp_command_is_constant_and_readonly(self):
        with patch('openfonerecover.devices._run',return_value=result('[]')) as run:
            windows_pnp()
        args=run.call_args.args[0]
        self.assertEqual(args[-1],PNP_SCRIPT)
        self.assertIn('-PresentOnly',PNP_SCRIPT)
        self.assertNotIn('-ExecutionPolicy',args)
        self.assertNotIn('Disable-PnpDevice',PNP_SCRIPT)

    def test_windows_fallback_without_native_tools(self):
        usb={'status':'usb_candidates','devices':[{'label':'Apple USB device'}],'detail':'USB visible'}
        native={'status':'missing_dependency','devices':[],'detail':'no tools'}
        with patch('openfonerecover.devices.sys.platform','win32'),patch(
            'openfonerecover.devices.native_discover',return_value=native),patch(
            'openfonerecover.devices.windows_pnp',return_value=usb):
            data=discover()
        self.assertEqual(data['status'],'usb_candidates')
        self.assertEqual(data['devices'],usb['devices'])

    def test_windows_pnp_empty_vs_error(self):
        native={'status':'missing_dependency','devices':[],'detail':'missing'}
        with patch('openfonerecover.devices.sys.platform','win32'),patch(
            'openfonerecover.devices.native_discover',return_value=native),patch(
            'openfonerecover.devices.windows_pnp',return_value={'status':'no_devices','devices':[],'detail':'none'}):
            self.assertEqual(discover()['status'],'no_devices')
