"""v0.8.2 regression checks. Every USB observation and changing command is MOCKED."""
from dataclasses import replace
from pathlib import Path
from threading import Event
import subprocess,time,unittest
from unittest.mock import Mock,patch
import test_restore_v06 as rf
import test_v08 as nf
from openfonerecover import recovery_info as q,normal_recovery as n,restore as r
from openfonerecover.no_backup import scan_summary,scan_rows
from openfonerecover import no_backup as nb
from openfonerecover.backup import OperationCancelled

OBS={'product_type':'iPhone17,2','hardware_model':'d94ap','chip_id':'0x8140','board_id':'0xe','ecid':'0x11','mode':'recovery'}
def report():
 return {'normal_usb':{'status':'no_devices','devices':[]},'recovery_query':{'status':'ok','observation':dict(OBS),'returncode':0,'category':'RECOVERY_OBSERVED','detail':'Read-only observation'},'device_changes_performed':False}

class RecoveryDiagnosticsTests(unittest.TestCase):
 def query(self,result=None,error=None):
  with patch.object(q,'optional_tool',return_value='/mock/irecovery'),patch.object(q,'_run',return_value=result,side_effect=error) as run:
   value=q.query_recovery()
  return value,run
 def test_success_with_empty_normal_has_recovery_row_and_no_false_no_device_headline(self):
  value=report();self.assertTrue(scan_summary(value).startswith('Observed recovery device: iPhone 16 Pro Max'));self.assertEqual(len(scan_rows(value)),1);self.assertEqual(scan_rows(value)[0]['backend'],'libirecovery');self.assertNotIn('0x11',str(scan_rows(value)))
 def test_cancel_before_between_and_after_queries_returns_no_partial_report(self):
  for stage in ('before','normal','recovery'):
   with self.subTest(stage=stage):
    event=Event()
    if stage=='before':event.set()
    def discover(cancel):
     if stage=='normal':cancel.set()
     return {'status':'ok','devices':[{'backend':'libimobiledevice','product_type':'iPhone17,2'}]}
    def recovery(cancel):
     if stage=='recovery':cancel.set()
     return report()['recovery_query']
    with patch.object(nb,'discover',side_effect=discover) as normal,patch.object(nb,'query_recovery',side_effect=recovery) as query,self.assertRaisesRegex(OperationCancelled,'partial observations discarded'):nb.scan_no_backup(event)
    if stage=='before':normal.assert_not_called()
    if stage!='recovery':query.assert_not_called()
 def test_native_runtime_status_variants(self):
  for code in (0xc0000135,0xc000007b,0xc0000142,-1073741515):
   with self.subTest(code=code):
    value,_=self.query(subprocess.CompletedProcess([],code,'','PRIVATE SERIAL'));self.assertEqual(value['category'],'NATIVE_RUNTIME_LOAD_FAILED');self.assertEqual(value['returncode'],code);self.assertNotIn('PRIVATE',str(value))
 def test_access_error_is_distinct_and_sanitized(self):
  value,_=self.query(subprocess.CompletedProcess([],7,'','access denied ECID SECRET'));self.assertEqual(value['category'],'USB_ACCESS_FAILED');self.assertEqual(value['returncode'],7);self.assertNotIn('SECRET',str(value))
 def test_unavailable_interface_not_lock_or_firmware_rejection(self):
  value,_=self.query(subprocess.CompletedProcess([],1,'','Unable to connect to device'));self.assertEqual(value['category'],'RECOVERY_INTERFACE_UNAVAILABLE');self.assertIsNone(value['observation']);self.assertIn('No lock diagnosis',value['detail'])
 def test_timeout(self):
  value,_=self.query(error=subprocess.TimeoutExpired('PRIVATE',12));self.assertEqual(value['category'],'QUERY_TIMEOUT');self.assertNotIn('PRIVATE',str(value))
 def test_parse_and_bounded_output_failures(self):
  for text in ('not metadata','MODE: Recovery\nMODE: Recovery','MODE: Recovery\n'+('x'*20000)):
   with self.subTest(length=len(text)):
    value,_=self.query(subprocess.CompletedProcess([],0,text,''));self.assertEqual(value['category'],'QUERY_PARSE_FAILED');self.assertIsNone(value['observation'])
 def test_encoding_failure(self):
  value,_=self.query(error=UnicodeError('PRIVATE'));self.assertEqual(value['category'],'QUERY_ENCODING_FAILED');self.assertNotIn('PRIVATE',str(value))
 def test_launch_failure(self):
  value,_=self.query(error=FileNotFoundError(2,'PRIVATE'));self.assertEqual(value['category'],'NATIVE_LAUNCH_FAILED');self.assertNotIn('PRIVATE',str(value))
 def test_missing_tool_and_cancel_never_launch(self):
  with patch.object(q,'optional_tool',return_value=None),patch.object(q,'_run') as run:self.assertEqual(q.query_recovery()['category'],'TOOL_MISSING');run.assert_not_called()
  event=Event();event.set()
  with patch.object(q,'optional_tool',return_value='/mock'),patch.object(q,'_run') as run:self.assertEqual(q.query_recovery(event)['category'],'CANCELLED');run.assert_not_called()

class FreshRecoveryFallbackTests(unittest.TestCase):
 def setUp(self):
  self.f=nf.NormalFlowTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
 def inaccessible(self,*args):raise r.RestoreError('DEVICE_INACCESSIBLE')
 def test_preparation_finds_same_fresh_recovery_without_any_entry_or_erase(self):
  s=n.prepare_normal(self.f.plan,self.f.obs.udid,observer=self.inaccessible,probe=lambda:self.f.backend,recovery_observer=self.f.recovery_observer)
  self.assertIsInstance(s,r.EraseSession);self.assertEqual(s.plan.target.source,'observed-libirecovery');self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_execution_same_recovery_uses_no_entry_command(self):
  result=self.f.run_session(observer=self.inaccessible);self.assertEqual(result['recovery_entry'],'ALREADY_IN_RECOVERY_VERIFIED');self.assertEqual(result['status'],'BACKEND_COMPLETED');self.f.entry.assert_not_called();self.f.erase.assert_called_once()
 def test_recovery_fallback_rejects_each_changed_identity_or_mode(self):
  for change in ({'identifier':'0x12'},{'product_type':'iPhone98,1'},{'hardware_model':'otherap'},{'chip_id':0x8001},{'board_id':3},None):
   with self.subTest(change=change):
    target=replace(self.f.recovery,**change) if change else self.f.recovery;mode='recovery' if change else 'dfu'
    with self.assertRaises(r.RestoreError):self.f.run_session(observer=self.inaccessible,recovery_observer=lambda *args:(target,mode))
  self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_inaccessible_both_modes_blocks_restore(self):
  with self.assertRaisesRegex(r.RestoreError,'Recovery interface also unavailable'):self.f.run_session(observer=self.inaccessible,recovery_observer=Mock(side_effect=r.RestoreError('unavailable')))
  self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_entry_failure_still_blocks_restore(self):
  self.f.entry.side_effect=r.RestoreError('failed entry')
  with self.assertRaisesRegex(r.RestoreError,'Recovery entry failed'):self.f.run_session()
  self.f.erase.assert_not_called()
 def test_newly_probed_backend_cannot_inherit_existing_consent(self):
  s=self.f.prepare();c=n.normal_gui_consent(s,n.binding(s),True)
  def prepare(plan,cancel):return r.prepare_erase(plan,cancel,probe=lambda:replace(self.f.backend,version='different backend'),observer=self.f.recovery_observer)
  with self.assertRaisesRegex(r.RestoreError,'backend changed'):
   n.execute_normal(s,c,observer=lambda *args:self.f.obs,recovery_observer=self.f.recovery_observer,entry_runner=self.f.entry,prepare=prepare,execute=Mock())
  self.f.erase.assert_not_called()
 def test_slow_recovery_fallback_keeps_original_expiry(self):
  s=self.f.prepare();c=n.normal_gui_consent(s,n.binding(s),True);clock=[time.monotonic()]
  def slow(*args):clock[0]+=301;return self.f.recovery,'recovery'
  with patch.object(r.time,'monotonic',side_effect=lambda:clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.f.run_session(s,c,observer=self.inaccessible,recovery_observer=slow)
  self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_preparation_fallback_downgrade_never_invents_current_version(self):
  session=n.prepare_normal(self.f.plan,self.f.obs.udid,intent='downgrade-erase',observer=self.inaccessible,probe=lambda:self.f.backend,recovery_observer=self.f.recovery_observer)
  context=dict(session.version_context);self.assertEqual(context['direction'],'UNKNOWN_CURRENT_VERSION');self.assertEqual(context['current_source'],'unknown');self.assertNotEqual(context.get('verified_downgrade'),'True');self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_gui_consent_rejects_false_and_changed_binding(self):
  for accepted,key in ((False,'correct'),(True,'changed')):
   s=self.f.prepare()
   with self.assertRaises(r.RestoreError):n.normal_gui_consent(s,n.binding(s) if key=='correct' else key,accepted)

class CombinedRefreshTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from PySide6.QtWidgets import QApplication
  cls.app=QApplication.instance() or QApplication([])
 def setUp(self):
  from openfonerecover.gui import MainWindow
  self.w=MainWindow(auto_refresh=False);self.errors=[];self.w._show_error=self.errors.append;self.w.show();self.app.processEvents()
 def idle(self):
  end=time.monotonic()+5
  while self.w._worker is not None and time.monotonic()<end:self.app.processEvents();time.sleep(.003)
  self.app.processEvents();self.assertIsNone(self.w._worker)
 def tearDown(self):self.w.firmware_view._timer.stop();self.idle();self.w.close();self.app.processEvents()
 def check_recovery(self):
  self.assertEqual(self.w.device_model.rowCount(),1);self.assertIsNotNone(self.w.firmware_view.target.currentData());self.assertIn('Observed recovery',self.w.status.text());self.assertIn('iPhone 16 Pro Max',self.w.firmware_view.target.currentText())
 def test_sidebar_refresh_detects_recovery(self):
  with patch('openfonerecover.gui.scan_no_backup',return_value=report()) as scan:self.w.refresh_devices();self.idle();scan.assert_called_once()
  self.check_recovery()
 def test_home_detects_recovery(self):
  with patch('openfonerecover.no_backup_gui.scan_no_backup',return_value=report()):self.w.no_backup_view.scan.click();self.idle()
  self.check_recovery()
 def test_firmware_detects_recovery(self):
  with patch('openfonerecover.firmware_gui.scan_no_backup',return_value=report()):self.w.firmware_view.check_devices();self.idle()
  self.check_recovery()
 def test_startup_queries_combined_scan(self):
  from openfonerecover.gui import MainWindow
  with patch('openfonerecover.gui.scan_no_backup',return_value=report()) as scan:
   other=MainWindow(auto_refresh=True);other._show_error=self.errors.append
   try:
    end=time.monotonic()+5
    while (not scan.called or other._worker is not None) and time.monotonic()<end:self.app.processEvents();time.sleep(.003)
    scan.assert_called_once();self.assertIsNone(other._worker);self.assertEqual(other.device_model.rowCount(),1);self.assertIsNotNone(other.firmware_view.target.currentData())
   finally:other.close();self.app.processEvents()
 def test_failed_refresh_does_not_leave_stale_device_or_preparation(self):
  self.w._kind='device refresh';self.w._receive(report());self.assertEqual(self.w.device_model.rowCount(),1)
  with patch('openfonerecover.gui.scan_no_backup',side_effect=RuntimeError('mock scan failed')):
   self.w.refresh_devices();self.assertEqual(self.w.device_model.rowCount(),0);self.assertEqual(self.w.device_detail.toPlainText(),'');self.idle()
  self.assertEqual(self.w.firmware_view.target.count(),1);self.assertIsNone(self.w.firmware_view.erase_session);self.assertTrue(self.errors)
 def test_cancelled_async_scan_discards_partial_normal_and_recovery_results(self):
  for stage in ('normal','recovery'):
   with self.subTest(stage=stage):
    self.w._kind='device refresh';self.w._receive(report());self.assertEqual(self.w.device_model.rowCount(),1)
    def normal(cancel):
     if stage=='normal':cancel.set()
     return {'status':'ok','devices':[{'backend':'libimobiledevice','product_type':'iPhone17,2'}]}
    def recovery(cancel):
     if stage=='recovery':cancel.set()
     return report()['recovery_query']
    with patch.object(nb,'discover',side_effect=normal),patch.object(nb,'query_recovery',side_effect=recovery):self.w.refresh_devices();self.idle()
    self.assertEqual(self.w.device_model.rowCount(),0);self.assertEqual(self.w.firmware_view.target.count(),1);self.assertIsNone(self.w.firmware_view.erase_session);self.assertEqual(self.w.device_detail.toPlainText(),'');self.assertIn('cancelled',self.w.status.text());self.assertNotIn('Observed recovery',self.w.no_backup_view.summary.text())
 def test_cancel_after_worker_returns_before_queued_receive_discards_result(self):
  from types import SimpleNamespace
  event=Event();event.set();self.w._kind='device refresh';self.w._worker=SimpleNamespace(cancel=event)
  try:self.w._receive(report())
  finally:self.w._worker=None
  self.assertEqual(self.w.device_model.rowCount(),0);self.assertEqual(self.w.firmware_view.target.count(),1);self.assertIn('cancelled',self.w.status.text())
 def test_diagnostics_survive_condition_changes_and_pnp_only_gets_guidance(self):
  value=report();value['normal_usb']['devices']=[{'backend':'Windows PnP','usb_status':'present'}];value['recovery_query']={'status':'not_accessible','category':'USB_ACCESS_FAILED','detail':'sanitized access detail','observation':None}
  self.w.no_backup_view.receive(value);view=self.w.no_backup_view;view.symptom.setCurrentIndex(1)
  self.assertIn('sanitized access detail',view.details.toPlainText());self.assertIn('data-capable',view.details.toPlainText());self.assertEqual(scan_rows(value)[0]['backend'],'Windows PnP')
 def test_same_model_targets_are_distinguishable_and_not_guessed(self):
  view=self.w.firmware_view;view.receive_devices(report());view.add_recovery(dict(OBS,ecid='0x12'))
  self.assertEqual(view.target.currentIndex(),0);self.assertNotEqual(view.target.itemText(1),view.target.itemText(2))

class RealConfirmationDialogTests(unittest.TestCase):
 setUpClass=classmethod(CombinedRefreshTests.setUpClass.__func__)
 idle=CombinedRefreshTests.idle
 tearDown=CombinedRefreshTests.tearDown
 # Do not inherit scan tests as extra coverage; each specific new method tests actual modal behavior.
 def setUp(self):
  CombinedRefreshTests.setUp(self);self.f=rf.RestoreTests();self.f.setUp();self.addCleanup(self.f.doCleanups);self.s=self.f.session();self.v=self.w.firmware_view;self.v.plan=self.s.plan;self.v.erase_session=self.s;self.v.busy(False);self.w.tabs.setCurrentWidget(self.v)
 def interact(self,action,mutate=None):
  from PySide6.QtCore import QTimer,Qt
  from PySide6.QtWidgets import QApplication,QMessageBox
  from PySide6.QtTest import QTest
  errors=[];properties=[]
  def act():
   box=QApplication.activeModalWidget()
   try:
    if not isinstance(box,QMessageBox):raise AssertionError('actual confirmation modal missing')
    properties.append((box.defaultButton().text(),box.escapeButton().text(),box.text()))
    self.f.runner.assert_not_called()
    if mutate:mutate()
    if action=='escape':QTest.keyClick(box,Qt.Key_Escape)
    elif action=='close':box.close()
    elif action=='return':QTest.keyClick(box,Qt.Key_Return)
    else:next(b for b in box.buttons() if b.text()==action).click()
   except BaseException as exc:
    errors.append(str(exc))
    if box:box.close()
  watchdog=QTimer();watchdog.setSingleShot(True)
  def timeout():
   errors.append('modal watchdog fired');box=QApplication.activeModalWidget()
   if box:box.close()
  watchdog.timeout.connect(timeout);watchdog.start(2000);QTimer.singleShot(0,act)
  try:result=self.v.confirm_erase()
  finally:watchdog.stop()
  self.assertFalse(errors,errors);self.assertTrue(properties);self.assertEqual(properties[0][:2],('Cancel','Cancel'));self.assertIn('PERMANENT DATA LOSS',properties[0][2]);return result
 def execute(self,session,consent,cancel,event):return r.execute_erase(session,consent,cancel,event,runner=self.f.runner,observer=self.f.observer,hasher=lambda p:'a'*64)
 def test_real_cancel_dialog_never_authorizes_or_launches(self):
  self.assertFalse(self.interact('Cancel'));self.assertFalse(self.s.consumed);self.assertFalse(self.errors);self.f.runner.assert_not_called()
 def test_real_escape_dialog_never_authorizes_or_launches(self):self.assertFalse(self.interact('escape'));self.assertFalse(self.s.consumed);self.f.runner.assert_not_called()
 def test_real_window_close_never_authorizes_or_launches(self):self.assertFalse(self.interact('close'));self.assertFalse(self.s.consumed);self.f.runner.assert_not_called()
 def test_real_return_uses_default_cancel(self):self.assertFalse(self.interact('return'));self.assertFalse(self.s.consumed);self.f.runner.assert_not_called()
 def test_real_proceed_uses_bound_adapter_exactly_once(self):
  with patch('openfonerecover.firmware_gui.execute_erase',side_effect=self.execute):
   self.assertTrue(self.interact('Erase and proceed'));self.assertFalse(self.v.confirm_erase());self.idle()
  self.f.runner.assert_called_once();self.assertTrue(self.s.consumed);self.assertIsNone(self.v.erase_session);self.assertIn('BACKEND_COMPLETED',self.w.status.text())
 def test_real_dialog_changed_preparation_blocks(self):
  self.assertFalse(self.interact('Erase and proceed',mutate=lambda:self.v.invalidate()));self.f.runner.assert_not_called();self.assertTrue(self.errors)
 def test_real_dialog_expired_preparation_blocks(self):
  self.s.created-=301;self.assertFalse(self.interact('Erase and proceed'));self.f.runner.assert_not_called();self.assertTrue(self.errors)
 def test_real_dialog_file_changed_before_yes_blocks_at_adapter(self):
  with patch('openfonerecover.firmware_gui.execute_erase',side_effect=self.execute):
   self.assertTrue(self.interact('Erase and proceed',mutate=lambda:self.f.path.write_bytes(self.f.path.read_bytes()+b'changed')));self.idle()
  self.f.runner.assert_not_called();self.assertTrue(self.errors)
 def test_real_dialog_device_changed_before_yes_blocks_at_adapter(self):
  self.f.observer.return_value=(replace(self.f.target,identifier='0x12'),'recovery')
  with patch('openfonerecover.firmware_gui.execute_erase',side_effect=self.execute):self.assertTrue(self.interact('Erase and proceed'));self.idle()
  self.f.runner.assert_not_called();self.assertTrue(self.errors)
