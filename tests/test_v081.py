"""v0.8.1 regressions. Every changing process/device observation is MOCKED."""
from contextlib import redirect_stdout,redirect_stderr
from dataclasses import replace
import io,json,math,tempfile,time,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import test_restore_v06 as rf
import test_v08 as nf
import test_v07 as af
from openfonerecover import restore as r,normal_recovery as n,activation as a
from openfonerecover.cli import main

class WindowTests(unittest.TestCase):
 def test_cutoff_is_strict_for_both_original_ages(self):
  with patch.object(r.time,'monotonic',return_value=1000):
   r.require_fresh(700.0001,999)
   for ages in [(700,999),(999,700),(699,999),(1001,999),(float('nan'),999)]:
    with self.subTest(ages=ages),self.assertRaisesRegex(r.RestoreError,'expired'):r.require_fresh(*ages)
 def test_all_low_level_changing_adapters_require_guard(self):
  with patch('subprocess.Popen') as spawn,patch('subprocess.run') as run:
   for call in [lambda:r.run_backend(['unused'],lambda x:None),lambda:a.activation_runner(['unused'],lambda x:None),lambda:n.enter_runner(['unused'])]:
    with self.assertRaises(TypeError):call()
   spawn.assert_not_called();run.assert_not_called()
 def test_entry_guard_rejection_prevents_real_subprocess_boundary(self):
  with patch.object(n.subprocess,'run') as run,self.assertRaises(r.RestoreError):n.enter_runner(['unused'],prelaunch=Mock(side_effect=r.RestoreError('expired')))
  run.assert_not_called()
 def test_restore_guard_runs_after_slow_temp_setup(self):
  self.check_slow_setup(r.run_backend)
 def test_activation_guard_runs_after_slow_temp_setup(self):
  self.check_slow_setup(a.activation_runner)
 def check_slow_setup(self,runner):
  clock=[1000.];original=tempfile.TemporaryDirectory
  class SlowDirectory:
   def __init__(self,*args,**kwargs):pass
   def __enter__(self):
    self.temp=original();value=self.temp.__enter__();clock[0]+=301;return value
   def __exit__(self,*args):return self.temp.__exit__(*args)
  with patch.object(r.time,'monotonic',side_effect=lambda:clock[0]),patch('tempfile.TemporaryDirectory',side_effect=SlowDirectory),patch('subprocess.Popen') as spawn,self.assertRaisesRegex(r.RestoreError,'expired'):
   runner(['unused'],lambda text:None,prelaunch=lambda:r.require_fresh(1000,1000))
  spawn.assert_not_called()

class RestoreExpiryTests(unittest.TestCase):
 def setUp(self):
  self.f=rf.RestoreTests();self.f.setUp();self.addCleanup(self.f.doCleanups);self.s=self.f.session();self.c=r.consent_for(self.s,r.confirmation_text(self.s));self.clock=[time.monotonic()]
 def execute(self,**kw):return r.execute_erase(self.s,self.c,runner=self.f.runner,observer=kw.pop('observer',self.f.observer),hasher=kw.pop('hasher',lambda p:'a'*64),**kw)
 def delay_check(self,name):
  original=getattr(r,name)
  def slow(*args,**kw):
   result=original(*args,**kw);self.clock[0]+=301;return result
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),patch.object(r,name,side_effect=slow),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute()
  self.f.runner.assert_not_called()
 def test_original_301_second_hash_repro_now_zero_runners(self):self.delay_check('validate_prepared')
 def test_slow_payload_validation_expires_before_launch(self):self.delay_check('validate_payload_paths')
 def test_slow_each_tool_hash_expires_before_launch(self):
  def slow(path):self.clock[0]+=301;return 'a'*64
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute(hasher=slow)
  self.f.runner.assert_not_called()
 def test_slow_query_tool_hash_expires_before_launch(self):
  calls=[0]
  def slow(path):
   calls[0]+=1
   if calls[0]==2:self.clock[0]+=301
   return 'a'*64
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute(hasher=slow)
  self.f.runner.assert_not_called()
 def test_slow_native_dll_hash_expires_before_launch(self):
  self.s.backend=replace(self.s.backend,native_directory='/mock',native_files=(('dependency.dll','a'*64),));self.c=r.consent_for(self.s,r.confirmation_text(self.s))
  def slow(path):
   if Path(path).name=='dependency.dll':self.clock[0]+=301
   return 'a'*64
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute(hasher=slow)
  self.f.runner.assert_not_called()
 def test_slow_fresh_target_check_expires_before_launch(self):
  def slow(*args):self.clock[0]+=301;return self.f.target,'recovery'
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute(observer=slow)
  self.f.runner.assert_not_called()
 def test_slow_last_progress_callback_cannot_outlive_consent(self):
  def slow(text):
   if text.startswith('ACTIVE ERASE'):self.clock[0]+=301
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute(on_event=slow)
  self.f.runner.assert_not_called()
 def test_nonexpired_delay_launches_mock_once(self):
  def slow(*args):self.clock[0]+=20;return self.f.target,'recovery'
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]):self.assertEqual(self.execute(observer=slow)['status'],'BACKEND_COMPLETED')
  self.f.runner.assert_called_once()
 def test_expiry_after_valid_start_does_not_abort_flash(self):
  def active(argv,event):self.clock[0]+=600;return 0
  self.f.runner.side_effect=active
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]):self.assertEqual(self.execute()['status'],'BACKEND_COMPLETED')
  self.f.runner.assert_called_once()
 def test_real_adapter_guard_receives_original_ages(self):
  def adapter(argv,event,*,prelaunch):
   self.clock[0]+=301;prelaunch();raise AssertionError('must not launch')
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),patch.object(r,'run_backend',side_effect=adapter),self.assertRaisesRegex(r.RestoreError,'expired'):
   r.execute_erase(self.s,self.c,observer=self.f.observer,hasher=lambda p:'a'*64)

class NormalExpiryTests(unittest.TestCase):
 def setUp(self):
  self.f=nf.NormalFlowTests();self.f.setUp();self.addCleanup(self.f.doCleanups);self.s=self.f.prepare();self.c=n.normal_consent(self.s,n.normal_phrase(self.s));self.clock=[time.monotonic()]
 def test_slow_pre_entry_hash_blocks_both_changing_runners(self):
  original=n.validate_prepared
  def slow(*args):value=original(*args);self.clock[0]+=301;return value
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),patch.object(n,'validate_prepared',side_effect=slow),self.assertRaisesRegex(r.RestoreError,'expired'):self.f.run_session(self.s,self.c)
  self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_slow_native_hash_blocks_entry(self):
  original=n.file_hash
  def slow(path):value=original(path);self.clock[0]+=301;return value
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),patch.object(n,'file_hash',side_effect=slow),self.assertRaisesRegex(r.RestoreError,'expired'):self.f.run_session(self.s,self.c)
  self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_slow_fresh_normal_observation_blocks_entry(self):
  def slow(*args):self.clock[0]+=301;return self.f.obs
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.f.run_session(self.s,self.c,observer=slow)
  self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_slow_ui_event_blocks_entry(self):
  def slow(text):self.clock[0]+=301
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.f.run_session(self.s,self.c,on_event=slow)
  self.f.entry.assert_not_called();self.f.erase.assert_not_called()
 def test_expiry_during_recovery_wait_blocks_restore(self):
  def slow(*args):self.clock[0]+=301;return self.f.recovery,'recovery'
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.f.run_session(self.s,self.c,recovery_observer=slow)
  self.f.entry.assert_called_once();self.f.erase.assert_not_called()
 def test_transition_preserves_original_session_and_consent_ages(self):
  def prepare(plan,cancel):
   self.clock[0]+=200
   return r.prepare_erase(plan,cancel,probe=lambda:self.f.backend,observer=self.f.recovery_observer)
  def execute(s,c,cancel,event,runner):
   self.assertEqual(s.created,self.s.created);self.assertEqual(c.created,self.c[2])
   original=r.validate_prepared
   def slow(*args):value=original(*args);self.clock[0]+=101;return value
   with patch.object(r,'validate_prepared',side_effect=slow):return r.execute_erase(s,c,cancel,event,runner=runner,observer=self.f.recovery_observer)
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):
   n.execute_normal(self.s,self.c,observer=lambda *args:self.f.obs,recovery_observer=self.f.recovery_observer,entry_runner=self.f.entry,erase_runner=self.f.erase,prepare=prepare,execute=execute)
  self.f.entry.assert_called_once();self.f.erase.assert_not_called()

class ActivationExpiryTests(unittest.TestCase):
 def setUp(self):
  self.f=af.ActivationTests();self.f.setUp();self.s=self.f.session();self.c=a.activation_consent(self.s,a.activation_phrase(self.s));self.clock=[time.monotonic()]
 def execute(self,**kw):return a.execute_activation(self.s,self.c,runner=self.f.runner,observer=kw.pop('observer',self.f.observer),hasher=kw.pop('hasher',lambda p:'a'*64),**kw)
 def test_slow_tool_hash_blocks_activation(self):
  def slow(path):self.clock[0]+=301;return 'a'*64
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute(hasher=slow)
  self.f.runner.assert_not_called()
 def test_slow_fresh_observation_blocks_activation(self):
  def slow(*args):self.clock[0]+=301;return self.f.obs
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),self.assertRaisesRegex(r.RestoreError,'expired'):self.execute(observer=slow)
  self.f.runner.assert_not_called()
 def test_real_adapter_gets_final_original_age_guard(self):
  def adapter(argv,event,*,prelaunch):self.clock[0]+=301;prelaunch()
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]),patch.object(a,'activation_runner',side_effect=adapter),self.assertRaisesRegex(r.RestoreError,'expired'):
   a.execute_activation(self.s,self.c,observer=self.f.observer,hasher=lambda p:'a'*64)
 def test_active_operation_is_not_killed_or_automatically_retried(self):
  def active(argv,event):self.clock[0]+=600;return {'returncode':0,'challenge':False}
  self.f.runner.side_effect=active;self.f.observer.side_effect=[self.f.obs,replace(self.f.obs,state='Activated')]
  with patch.object(r.time,'monotonic',side_effect=lambda:self.clock[0]):self.assertEqual(self.execute()['status'],'ACTIVATED_REPORTED_AFTER_RETRY')
  with self.assertRaises(r.RestoreError):self.execute()
  self.f.runner.assert_called_once()

class HomeSignalTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from PySide6.QtWidgets import QApplication
  cls.app=QApplication.instance() or QApplication([])
 def setUp(self):
  from openfonerecover.gui import MainWindow
  self.w=MainWindow(auto_refresh=False);self.w.show();self.app.processEvents();self.v=self.w.no_backup_view
  from PySide6.QtWidgets import QPushButton
  next(b for b in self.v.findChildren(QPushButton) if b.text()=='Connection / condition details').click();self.app.processEvents()
 def tearDown(self):self.w.close();self.app.processEvents()
 def test_visible_symptom_guidance_updates_on_signal(self):
  old=self.v.details.toPlainText();self.v.symptom.setCurrentIndex(1);self.app.processEvents();self.assertTrue(self.v.details.isVisible());self.assertNotEqual(old,self.v.details.toPlainText())
 def test_preference_refreshes_guidance_without_authorizing_erase(self):
  old=self.v.details.toPlainText();self.v.preference.setCurrentIndex(1);self.app.processEvents();self.assertNotEqual(old,self.v.details.toPlainText());self.assertEqual(self.w.firmware_view.preference.currentData(),'keep');self.assertFalse(self.w.firmware_view.execute_button.isEnabled())
 def test_separate_guidance_sidebar_button_still_generates(self):
  old=self.w.plan_text.toPlainText();self.w.plan_condition.setCurrentIndex(1);self.w.plan_button.click();self.app.processEvents();self.assertNotEqual(old,self.w.plan_text.toPlainText())
 def test_cancelled_confirmation_never_starts_worker(self):
  f=rf.RestoreTests();f.setUp();self.addCleanup(f.doCleanups);s=f.session();v=self.w.firmware_view;v.plan=s.plan;v.erase_session=s
  with patch('openfonerecover.firmware_gui.QInputDialog.getMultiLineText',return_value=('',False)),patch.object(self.w,'_start') as start:self.assertFalse(v.confirm_erase())
  start.assert_not_called();self.assertFalse(s.consumed)

class CliDeliveryTests(unittest.TestCase):
 def setUp(self):
  self.f=rf.RestoreTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
 def prepare(self,backend):
  out=io.StringIO()
  with redirect_stdout(out),patch.object(r,'probe_backend',return_value=backend),patch.object(r,'observe_target',return_value=(self.f.target,'recovery')),patch('subprocess.Popen') as spawn:
   code=main(['restore-prepare',str(self.f.path),'--ecid','0x11'])
  self.assertEqual(code,0);spawn.assert_not_called();return json.loads(out.getvalue())
 def test_verified_stack_reports_manifest_not_unbundled(self):
  backend=replace(self.f.backend,native_directory='/mock/native',native_files=(('idevicerestore.exe','a'*64),))
  data=self.prepare(backend);self.assertEqual(data['native_tools']['verified_manifest_files'],1);self.assertEqual(data['native_tools']['delivery'],'verified adjacent native stack');self.assertNotIn('tools not bundled',data['notice']);self.assertIn('GUI-only',data['notice'])
 def test_external_mock_context_does_not_claim_manifest_or_bundle(self):
  data=self.prepare(self.f.backend);self.assertEqual(data['native_tools']['verified_manifest_files'],0);self.assertIn('external backend',data['native_tools']['delivery'])
 def test_missing_secure_bundle_fails_without_path_fallback(self):self.rejected_bundle(None)
 def test_corrupt_secure_manifest_fails_without_path_fallback(self):self.rejected_bundle('{broken json')
 def test_unreviewed_profile_fails_without_path_fallback(self):self.rejected_bundle(json.dumps({'security_profile':'unreviewed'}))
 def rejected_bundle(self,record):
  with tempfile.TemporaryDirectory() as folder:
   if record is not None:(Path(folder)/'PROVENANCE.json').write_text(record)
   out=io.StringIO();err=io.StringIO()
   with redirect_stdout(out),redirect_stderr(err),patch.object(a,'native_directory',return_value=Path(folder)),patch('openfonerecover.runtime.shutil.which') as which,patch('subprocess.Popen') as spawn:
    code=main(['restore-prepare',str(self.f.path),'--ecid','0x11'])
   self.assertEqual(code,2);self.assertEqual(out.getvalue(),'');self.assertIn('Error:',err.getvalue());which.assert_not_called();spawn.assert_not_called()
