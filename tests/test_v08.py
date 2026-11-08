"""All changing device runners MOCKED; synthetic firmware is never flashed."""
import json,os,plistlib,subprocess,tempfile,time,unittest,zipfile
from dataclasses import replace
from pathlib import Path
from threading import Event
from unittest.mock import Mock,patch
from types import SimpleNamespace
from openfonerecover import normal_recovery as n,restore as r
from openfonerecover.activation import Observation
from openfonerecover.firmware import DeviceIdentity,prepare_recovery,inspect_ipsw,FirmwareError
from openfonerecover.firmware_fixture import synthetic_manifest
from openfonerecover.connection_help import connection_help
class NormalFlowTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.path=self.root/'SYNTHETIC.ipsw'
  manifest=synthetic_manifest();manifest['SupportedProductTypes']=['iPhone99,1']
  for identity in manifest['BuildIdentities']:identity['ApChipID']=0x8000;identity['Manifest']={'OS':{'Info':{'Path':'synthetic.dmg'}}}
  with zipfile.ZipFile(self.path,'w') as z:z.writestr('BuildManifest.plist',plistlib.dumps(manifest));z.writestr('synthetic.dmg',b'NEVER FLASH SYNTHETIC')
  self.report=inspect_ipsw(self.path);files={}
  for name in ['idevicerestore.exe','irecovery.exe','ideviceinfo.exe','ideviceenterrecovery.exe','dependency.dll']:
   p=self.root/name;p.write_bytes(b'SYNTHETIC NOT EXECUTABLE');files[name]=r.file_hash(p)
  self.backend=r.Backend(str(self.root/'idevicerestore.exe'),files['idevicerestore.exe'],'mock-version',str(self.root/'irecovery.exe'),files['irecovery.exe'],native_directory=str(self.root),native_files=tuple(files.items()))
  self.obs=Observation('a'*40,'iPhone99,1','syntheticap','99.1','99A2','Unactivated','UNKNOWN',17,chip_id=0x8000,board_id=2)
  self.target=n.normal_identity(self.obs);self.recovery=replace(self.target,source='observed-libirecovery',current_version='')
  self.plan=prepare_recovery(self.report,self.target,'erase');self.entry=Mock();self.erase=Mock(return_value=0);self.recovery_observer=Mock(return_value=(self.recovery,'recovery'))
 def prepare(self,**kw):return n.prepare_normal(kw.pop('plan',self.plan),self.obs.udid,observer=lambda *a:self.obs,probe=lambda:self.backend,**kw)
 def run_session(self,session=None,consent=None,**kw):
  session=session or self.prepare();consent=consent or n.normal_consent(session,n.normal_phrase(session))
  prepare=lambda plan,cancel:r.prepare_erase(plan,cancel,probe=lambda:self.backend,observer=self.recovery_observer)
  execute=lambda s,c,cancel,event,runner:r.execute_erase(s,c,cancel,event,runner=runner,observer=self.recovery_observer)
  return n.execute_normal(session,consent,observer=kw.pop('observer',lambda *a:self.obs),recovery_observer=kw.pop('recovery_observer',self.recovery_observer),entry_runner=self.entry,erase_runner=self.erase,prepare=prepare,execute=execute,**kw)
 def test_real_flow_arguments_but_both_runners_mocked(self):
  result=self.run_session();self.assertEqual(self.entry.call_args.args[0],[str(self.root/'ideviceenterrecovery.exe'),self.obs.udid]);self.assertIn('--erase',self.erase.call_args.args[0]);self.assertEqual(result['status'],'BACKEND_COMPLETED');self.assertIn('UNKNOWN',result['boot_state']);self.assertEqual(result['phone_usability'],'NOT VERIFIED')
 def test_prepare_performs_no_change(self):self.prepare();self.entry.assert_not_called();self.erase.assert_not_called()
 def test_no_consent_no_command(self):
  with self.assertRaises(FirmwareError):n.execute_normal(self.prepare(),None,entry_runner=self.entry)
  self.entry.assert_not_called()
 def test_typing_erase_selection_not_consent(self):
  with self.assertRaises(FirmwareError):n.normal_consent(self.prepare(),'erase')
 def test_phrase_binds_target_firmware_intent_and_trust(self):
  s=self.prepare();phrase=n.normal_phrase(s)
  for token in ['ENTER RECOVERY AND ERASE','iPhone99,1',s.plan.firmware.sha256,'TRUST SESSION','ACTIVATION LOCK','BUILD','INTENT']:self.assertIn(token,phrase)
 def test_keep_cannot_transition(self):
  with self.assertRaises(FirmwareError):self.prepare(plan=prepare_recovery(self.report,self.target,'keep'))
  self.entry.assert_not_called()
 def test_current_version_downgrade_is_observed(self):
  s=self.prepare(intent='downgrade-erase');self.assertEqual(dict(s.version_context)['current_source'],'observed-bound');self.assertEqual(dict(s.version_context)['direction'],'OLDER_SELECTED')
 def test_same_version_not_downgrade(self):
  self.obs=replace(self.obs,version='99.0')
  with self.assertRaises(FirmwareError):self.prepare(intent='downgrade-erase')
 def test_unknown_chip_normal_requires_manual_recovery(self):
  with self.assertRaisesRegex(FirmwareError,'manual Recovery'):n.normal_identity(replace(self.obs,chip_id=None))
 def test_unknown_board_normal_requires_manual_recovery(self):
  with self.assertRaises(FirmwareError):n.normal_identity(replace(self.obs,board_id=None))
 def test_unknown_ecid_normal_refused(self):
  with self.assertRaises(FirmwareError):n.normal_identity(replace(self.obs,ecid=None))
 def test_mismatched_observed_product_before_prepare(self):
  with self.assertRaises(FirmwareError):self.prepare(plan=replace(self.plan,target=replace(self.target,product_type='iPhone98,1')))
 def test_missing_entry_tool_not_simulated(self):
  (self.root/'ideviceenterrecovery.exe').unlink()
  with self.assertRaises((FirmwareError,OSError)):self.prepare()
 def test_entry_tool_tamper_after_consent(self):
  s=self.prepare();c=n.normal_consent(s,n.normal_phrase(s));Path(s.entry_path).write_bytes(b'changed')
  with self.assertRaises(FirmwareError):self.run_session(s,c)
  self.entry.assert_not_called()
 def test_dll_tamper_after_consent(self):
  s=self.prepare();c=n.normal_consent(s,n.normal_phrase(s));(self.root/'dependency.dll').write_bytes(b'changed')
  with self.assertRaises(FirmwareError):self.run_session(s,c)
  self.entry.assert_not_called()
 def test_firmware_tamper_before_entry(self):
  s=self.prepare();c=n.normal_consent(s,n.normal_phrase(s));self.path.write_bytes(self.path.read_bytes()+b'changed')
  with self.assertRaises(FirmwareError):self.run_session(s,c)
  self.entry.assert_not_called()
 def test_firmware_tamper_during_transition_no_flash(self):
  self.entry.side_effect=lambda args:self.path.write_bytes(self.path.read_bytes()+b'changed')
  with self.assertRaises(FirmwareError):self.run_session()
  self.erase.assert_not_called()
 def test_fresh_normal_target_change_no_entry(self):
  with self.assertRaises(FirmwareError):self.run_session(observer=lambda *a:replace(self.obs,ecid=18))
  self.entry.assert_not_called()
 def test_recovery_target_switch_no_flash(self):
  with self.assertRaises(FirmwareError):self.run_session(recovery_observer=lambda *a:(replace(self.recovery,identifier='0x12'),'recovery'))
  self.erase.assert_not_called()
 def test_recovery_board_change_no_flash(self):
  with self.assertRaises(FirmwareError):self.run_session(recovery_observer=lambda *a:(replace(self.recovery,board_id=4),'recovery'))
  self.erase.assert_not_called()
 def test_unexpected_dfu_transition_refused(self):
  with self.assertRaises(FirmwareError):self.run_session(recovery_observer=lambda *a:(self.recovery,'dfu'))
  self.erase.assert_not_called()
 def test_recovery_wait_timeout_no_flash(self):
  ticks=iter([0,0,2]);observer=Mock(side_effect=r.RestoreError('no device'))
  with self.assertRaisesRegex(FirmwareError,'not observed'):self.run_session(recovery_observer=observer,clock=lambda:next(ticks),wait=lambda seconds:None,timeout=1)
  self.entry.assert_called_once();self.erase.assert_not_called()
 def test_replay_blocked(self):
  s=self.prepare();c=n.normal_consent(s,n.normal_phrase(s));self.run_session(s,c)
  with self.assertRaises(FirmwareError):self.run_session(s,c)
  self.assertEqual(self.entry.call_count,1)
 def test_expired_consent(self):
  s=self.prepare();c=n.normal_consent(s,n.normal_phrase(s));c=(c[0],c[1],c[2]-301)
  with self.assertRaises(FirmwareError):self.run_session(s,c)
  self.entry.assert_not_called()
 def test_changed_intent_invalidates_consent(self):
  s=self.prepare();c=n.normal_consent(s,n.normal_phrase(s));s.intent='downgrade-erase'
  with self.assertRaises(FirmwareError):self.run_session(s,c)
 def test_entry_failure_no_flash(self):
  self.entry.side_effect=r.RestoreError('entry refused')
  with self.assertRaises(FirmwareError):self.run_session()
  self.erase.assert_not_called()
 def test_backend_failure_is_not_boot_success(self):
  self.erase.return_value=1;result=self.run_session();self.assertEqual(result['status'],'BACKEND_FAILED');self.assertIn('UNKNOWN',result['boot_state'])
 def test_cancel_before_entry(self):
  event=Event();event.set()
  with self.assertRaises(FirmwareError):self.run_session(cancel=event)
  self.entry.assert_not_called()
 def test_real_entry_runner_contract_mocked(self):
  with patch.object(n.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as runner:n.enter_runner(['/verified/entry','a'*40],prelaunch=lambda:None)
  self.assertFalse(runner.call_args.kwargs['shell']);self.assertEqual(runner.call_args.kwargs['stdin'],subprocess.DEVNULL)
 def test_entry_timeout_actionable_not_restore(self):
  with patch.object(n.subprocess,'run',side_effect=subprocess.TimeoutExpired('withheld',25)),self.assertRaisesRegex(FirmwareError,'No restore started'):n.enter_runner(['/verified/entry','a'*40],prelaunch=lambda:None)
class RuntimeAuditTests(unittest.TestCase):
 def test_frozen_bundle_path_outside_source_with_spaces(self):
  from openfonerecover import runtime
  with tempfile.TemporaryDirectory(prefix='app path with spaces ') as directory:
   root=Path(directory);(root/'native-tools').mkdir();tool=root/'native-tools/idevice_id.exe';tool.write_bytes(b'fixture');(root/'native-tools/PROVENANCE.json').write_text('{}')
   with patch.object(runtime.sys,'frozen',True,create=True),patch.object(runtime.sys,'executable',str(root/'OpenFoneRecover.exe')),patch.object(runtime.sys,'platform','win32'),patch.object(runtime.shutil,'which') as which:
    self.assertEqual(Path(runtime.optional_tool('idevice_id')).resolve(),tool.resolve());self.assertIn(' ',runtime.optional_tool('idevice_id'));self.assertIsNone(runtime.optional_tool('missing'));which.assert_not_called()
 def test_actionable_no_device_not_lock_diagnosis(self):
  help=connection_help('error','no_devices','not_accessible');text=json.dumps(help)
  for token in ['data-capable','Apple Devices','Trust','Service','Recovery','not an Activation Lock']:self.assertIn(token,text)
  self.assertFalse(help['changes_performed'])
class WizardClickTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from PySide6.QtWidgets import QApplication
  cls.app=QApplication.instance() or QApplication([])
 def setUp(self):
  from openfonerecover.gui import MainWindow
  self.window=MainWindow(auto_refresh=False);self.errors=[];self.window._show_error=self.errors.append;self.window.show();self.app.processEvents();self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
 def idle(self,timeout=5):
  deadline=time.monotonic()+timeout
  while self.window._worker is not None and time.monotonic()<deadline:self.app.processEvents();time.sleep(.003)
  self.app.processEvents();self.assertIsNone(self.window._worker)
 def tearDown(self):
  self.window.firmware_view._timer.stop();self.idle();self.window.close();self.app.processEvents()
 def click(self,widget):
  from PySide6.QtCore import Qt
  from PySide6.QtTest import QTest
  QTest.mouseClick(widget,Qt.LeftButton);self.app.processEvents()
 def test_home_firmware_card_reaches_real_file_picker(self):
  from openfonerecover.firmware_fixture import create_firmware_fixture
  path=create_firmware_fixture(Path(self.temp.name)/'SYNTHETIC.ipsw');view=self.window.firmware_view
  self.click(self.window.no_backup_view.cards['Install / Downgrade Firmware']);self.assertIs(self.window.tabs.currentWidget(),view)
  with patch('openfonerecover.firmware_gui.QFileDialog.getOpenFileName',return_value=(str(path),'')),patch('subprocess.Popen') as changing:
   self.click(view.choose);self.app.processEvents()
   deadline=time.monotonic()+3
   while view.plan is None and time.monotonic()<deadline:self.app.processEvents();time.sleep(.005)
   self.idle();changing.assert_not_called()
  self.assertIsNotNone(view.plan);self.assertIn('Firmware:',view.summary.text());self.assertFalse(view.execute_button.isEnabled());self.assertFalse(view.advanced.isVisible())
 def test_no_device_check_button_actionable_async(self):
  view=self.window.firmware_view;self.window.tabs.setCurrentWidget(view)
  report={'normal_usb':{'status':'no_devices','devices':[]},'recovery_query':{'status':'not_accessible','observation':None}}
  with patch('openfonerecover.firmware_gui.scan_no_backup',return_value=report):self.click(view.detect_button);self.idle()
  self.assertIn('Connection needs attention',view.summary.text());self.assertIn('data-capable',view.summary.text());self.assertFalse(view.execute_button.isEnabled())
 def test_recovery_target_is_selected_not_hidden_manual_default(self):
  view=self.window.firmware_view;view.add_recovery({'product_type':'iPhone99,1','hardware_model':'syntheticap','chip_id':'0x8000','board_id':'0x2','ecid':'0x11','mode':'recovery'})
  self.assertEqual(view.target.currentIndex(),1);self.assertEqual(view.target.currentData().source,'observed-libirecovery')
 def test_multiple_targets_never_guessed(self):
  view=self.window.firmware_view
  for ecid in ['0x11','0x12']:view.add_recovery({'product_type':'iPhone99,1','hardware_model':'syntheticap','chip_id':'0x8000','board_id':'0x2','ecid':ecid,'mode':'recovery'})
  self.assertEqual(view.target.currentIndex(),0)
 def test_explicit_erase_choice_not_mode_switch(self):
  view=self.window.firmware_view;view.operation_mode.setCurrentIndex(1);self.assertEqual(view.preference.currentData(),'keep');self.window.tabs.setCurrentWidget(view);self.click(view.erase_choice);self.assertEqual(view.preference.currentData(),'erase');self.assertFalse(view.execute_button.isEnabled())
 def test_intent_edit_invalidates_session(self):
  view=self.window.firmware_view;view.erase_session=Mock();view.operation_mode.setCurrentIndex(1);self.assertIsNone(view.erase_session);self.assertFalse(view.execute_button.isEnabled())
 def test_bad_typed_consent_no_runner(self):
  from openfonerecover.firmware_fixture import create_firmware_fixture
  view=self.window.firmware_view;path=create_firmware_fixture(Path(self.temp.name)/'SYNTHETIC.ipsw');plan=prepare_recovery(inspect_ipsw(path),DeviceIdentity('SyntheticPhone99,1','syntheticap',0x1234,2,source='observed-libirecovery',identifier='0x11',identifier_kind='ECID'),'erase');session=r.EraseSession(plan,Mock(),'recovery',time.monotonic());view.plan=plan;view.erase_session=session
  with patch('openfonerecover.firmware_gui.QInputDialog.getMultiLineText',return_value=('yes',True)),patch('openfonerecover.firmware_gui.execute_erase') as runner:view.confirm_erase();runner.assert_not_called()
  self.assertTrue(self.errors)

 def test_compatibility_card_is_not_activation_controls(self):
  self.click(self.window.no_backup_view.cards['Compatibility']);self.assertTrue(self.window.services_view.check_button.isVisible());self.assertFalse(self.window.services_view.status_button.isVisible())
  self.click(self.window.navigation['Activation']);self.assertTrue(self.window.services_view.status_button.isVisible());self.assertFalse(self.window.services_view.check_button.isVisible())
