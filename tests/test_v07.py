"""Synthetic metadata/firmware and injected runners only; NEVER invoke a phone."""
from dataclasses import replace
from datetime import date
import io,json,plistlib,subprocess,tempfile,time
from pathlib import Path
import unittest
from unittest.mock import Mock,patch
from openfonerecover import activation as a
from openfonerecover import downgrade as d
from openfonerecover import restore as r
from openfonerecover.jailbreak import check_compatibility
import test_restore_v06 as fixture_module
UDID='1'*40
class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.obs=a.Observation(UDID,'iPhone10,3','d22ap','16.6.1','20G81','Unactivated',ecid=17)
        self.backend=a.ActivationBackend('/mock/activate.exe','/mock/info.exe','a'*64,'ideviceactivation 1.0.0 ofr-tls-apple-2','/mock',(('ideviceactivation.exe','a'*64),('ideviceinfo.exe','a'*64)))
        self.observer=Mock(return_value=self.obs);self.runner=Mock(return_value={'returncode':0,'challenge':False})
    def session(self):return a.prepare_activation(UDID,observer=self.observer,probe=lambda:self.backend)
    def execute(self,s=None,c=None):
        s=s or self.session();c=c or a.activation_consent(s,a.activation_phrase(s))
        return a.execute_activation(s,c,runner=self.runner,observer=self.observer,hasher=lambda p:'a'*64)
    def metadata(self,**changes):
        data={'UniqueDeviceID':UDID,'ProductType':'iPhone10,3','HardwareModel':'D22AP','ProductVersion':'16.6.1','BuildVersion':'20G81','ActivationState':'Unactivated','UniqueChipID':17,'SIMStatus':'kCTSIMSupportSIMStatusReady'};data.update(changes)
        return subprocess.CompletedProcess([],0,plistlib.dumps(data).decode(),'')
    def test_actual_query_flags_no_pair_or_activation(self):
        with patch.object(a,'read_tool',return_value=self.metadata()) as run:
            observed=a.observe(UDID,'/mock/info')
        self.assertEqual(run.call_args.args[0],['/mock/info','-u',UDID,'-s','-x']);self.assertEqual(observed.ecid,17)
    def test_metadata_provenance_public_redacts_ids(self):
        result=a.diagnostics(UDID,observer=lambda value:self.obs);text=json.dumps(result)
        self.assertNotIn(UDID,text);self.assertNotIn('ecid',text);self.assertEqual(result['activation_lock'].split(';')[0],'UNKNOWN')
    def test_unknown_activation_state_not_guessed(self):
        with patch.object(a,'read_tool',return_value=self.metadata(ActivationState='aMadeUpState')):self.assertEqual(a.observe(UDID,'/mock').state,'UNKNOWN')
    def test_wrong_udid_is_refused(self):
        with patch.object(a,'read_tool',return_value=self.metadata(UniqueDeviceID='2'*40)),self.assertRaises(r.RestoreError):a.observe(UDID,'/mock')
    def test_malformed_metadata(self):
        for text in ('garbage','<plist><dict>','<!ENTITY x "unsafe">'):
            with patch.object(a,'read_tool',return_value=subprocess.CompletedProcess([],0,text,'')),self.assertRaises(r.RestoreError):a.observe(UDID,'/mock')
    def test_missing_exact_fields(self):
        with patch.object(a,'read_tool',return_value=self.metadata(HardwareModel='')),self.assertRaises(r.RestoreError):a.observe(UDID,'/mock')
    def test_oversized_metadata(self):
        with patch.object(a,'read_tool',return_value=subprocess.CompletedProcess([],0,'x'*(1024*1024+1),'')),self.assertRaises(r.RestoreError):a.observe(UDID,'/mock')
    def test_no_device_structured_not_lock_diagnosis(self):
        with patch.object(a,'read_tool',return_value=subprocess.CompletedProcess([],1,'','No device')):
            data=a.diagnostics(UDID,observer=lambda value:a.observe(value,'/mock'))
        self.assertEqual(data['status'],'UNAVAILABLE');self.assertEqual(data['activation_lock'],'UNKNOWN')
    def test_prepare_never_calls_operation(self):self.session();self.runner.assert_not_called()
    def test_already_activated_no_force_retry(self):
        self.observer.return_value=replace(self.obs,state='Activated')
        with self.assertRaises(r.RestoreError):self.session()
    def test_unknown_state_no_force_retry(self):
        self.observer.return_value=replace(self.obs,state='UNKNOWN')
        with self.assertRaises(r.RestoreError):self.session()
    def test_consent_mentions_apple_data_and_target(self):
        text=a.activation_phrase(self.session());self.assertIn(UDID,text);self.assertIn('SEND DEVICE ACTIVATION DATA TO APPLE',text)
    def test_wrong_consent(self):
        with self.assertRaises(r.RestoreError):a.activation_consent(self.session(),'yes')
    def test_missing_consent_no_spawn(self):
        with self.assertRaises(r.RestoreError):a.execute_activation(self.session(),None,runner=self.runner)
        self.runner.assert_not_called()
    def test_expired_session(self):
        s=self.session();s.created-=301
        with self.assertRaises(r.RestoreError):a.activation_consent(s,a.activation_phrase(s))
    def test_changed_target_invalidates_consent(self):
        s=self.session();self.observer.return_value=replace(self.obs,udid='2'*40)
        with self.assertRaises(r.RestoreError):self.execute(s)
        self.runner.assert_not_called()
    def test_changed_firmware_invalidates_consent(self):
        s=self.session();self.observer.return_value=replace(self.obs,build='20G99')
        with self.assertRaises(r.RestoreError):self.execute(s)
    def test_dll_tool_tamper_refuses(self):
        s=self.session();c=a.activation_consent(s,a.activation_phrase(s))
        with self.assertRaises(r.RestoreError):a.execute_activation(s,c,runner=self.runner,hasher=lambda p:'b'*64)
        self.runner.assert_not_called()
    def test_no_unpatched_tls_backend_allowed(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(a,'native_directory',return_value=Path(folder)),self.assertRaisesRegex(r.RestoreError,'disables TLS'):a.probe_activation()
    def test_expired_consent(self):
        s=self.session();c=a.activation_consent(s,a.activation_phrase(s))
        with self.assertRaises(r.RestoreError):self.execute(s,replace(c,created=c.created-301))
    def test_wrong_session_and_replay(self):
        s=self.session();other=self.session();c=a.activation_consent(other,a.activation_phrase(other))
        with self.assertRaises(r.RestoreError):self.execute(s,c)
        with self.assertRaises(r.RestoreError):self.execute(s,c)
    def test_exact_operation_argv_and_readback(self):
        s=self.session();self.observer.side_effect=[self.obs,replace(self.obs,state='Activated')]
        result=self.execute(s)
        self.assertEqual(self.runner.call_args.args[0],[self.backend.path,'activate','--udid',UDID,'--batch']);self.assertEqual(result['status'],'ACTIVATED_REPORTED_AFTER_RETRY')
        self.assertNotIn(UDID,json.dumps(result));self.assertIn('UNKNOWN',result['activation_lock'])
    def test_zero_exit_without_readback_activation_not_success(self):self.assertEqual(self.execute()['status'],'RETRY_NOT_VERIFIED')
    def test_backend_failure_not_success(self):
        self.runner.return_value={'returncode':1,'challenge':True};self.assertEqual(self.execute()['status'],'RETRY_NOT_VERIFIED')
    def test_readback_failure_unknown(self):
        s=self.session();self.observer.side_effect=[self.obs,r.RestoreError('inaccessible')]
        self.assertEqual(self.execute(s)['readback']['state'],'UNKNOWN')
    def test_carrier_ready_never_unlocked(self):
        result=a.carrier_guidance('kCTSIMSupportSIMStatusReady');self.assertEqual(result['carrier_lock'],'UNKNOWN');self.assertIn('Only your carrier',result['action'])
    def test_sim_pin_separate_mdm(self):self.assertIn('MDM',a.carrier_guidance()['action'])
    def test_activation_process_lifecycle_is_mocked(self):
        process=Mock();process.stdout=io.BytesIO(b'Server requires input for PASSWORD PRIVATE\n');process.wait.return_value=1
        with patch.object(a.subprocess,'Popen',return_value=process) as spawn:
            result=a.activation_runner(['/mock','activate','--udid',UDID,'--batch'],lambda text:self.assertNotIn('PRIVATE',text),prelaunch=lambda:None)
        self.assertTrue(result['challenge']);self.assertFalse(spawn.call_args.kwargs['shell']);process.kill.assert_not_called();process.terminate.assert_not_called()

class CompatibilityTests(unittest.TestCase):
    def check(self,**kw):
        values=dict(product='iPhone10,3',chip=0x8015,ios='16.6.1',build='20G81',host='Linux',mode='dfu',today=date(2026,11,8));values.update(kw);return check_compatibility(**values)
    def status(self,project='palera1n',**kw):return next(x['status'] for x in self.check(**kw)['results'] if x['project']==project)
    def test_exact_candidate_is_documentation_only(self):self.assertEqual(self.status(),'DOCUMENTED_CANDIDATE_ONLY');self.assertFalse(self.check()['execution_implemented'])
    def test_windows_and_wsl_not_supported_hosts(self):
        for host in ('Windows','WSL'):self.assertEqual(self.status(host=host),'HOST_WORKFLOW_UNSUPPORTED')
    def test_unknown_product_and_chip_disagreement(self):
        for data in ({'product':'iPhone99,1'},{'chip':0x8030},{'chip':None}):self.assertEqual(self.status(**data),'UNKNOWN')
    def test_unknown_beta_and_rc_and_missing_build(self):
        for data in ({'ios':'16.6 beta'},{'build':'20G5026e'},{'ios':'16.7','build':'20H18'},{'build':''},{'build':'20G99'}):self.assertEqual(self.status(**data),'UNKNOWN')
    def test_new_patch_version_unknown_not_green(self):
        for version in ('16.6.2','17.3.2','26.0.2','99.0'):self.assertEqual(self.status(ios=version),'UNKNOWN')
    def test_stale_snapshot_unknown(self):self.assertEqual(self.status(today=date(2027,1,1)),'UNKNOWN')
    def test_wrong_mode_is_prerequisite_not_success(self):self.assertEqual(self.status(mode='normal'),'PREREQUISITES_INCOMPLETE')
    def test_dopamine_upper_exact_boundary(self):
        self.assertEqual(self.status('Dopamine',product='iPhone13,2',chip=0x8101,ios='17.3.1',build='21D61',host='on-device',mode='normal'),'DOCUMENTED_CANDIDATE_ONLY')
        self.assertEqual(self.status('Dopamine',ios='17.3.2',build='21D99',host='on-device',mode='normal'),'UNKNOWN')
    def test_dopamine_windows_not_native_executor(self):self.assertEqual(self.status('Dopamine',host='Windows',mode='normal'),'HOST_WORKFLOW_UNSUPPORTED')
    def test_checkra1n_conservative_upper_bound(self):
        self.assertEqual(self.status('checkra1n 0.12.4 beta',ios='14.5',build='18E199'),'DOCUMENTED_CANDIDATE_ONLY')
        self.assertEqual(self.status('checkra1n 0.12.4 beta'),'OUTSIDE_RECORDED_SCOPE')
    def test_citations_dates_for_every_entry(self):
        for result in self.check()['results']:self.assertTrue(result['source'].startswith('https://'));self.assertEqual(result['retrieved'],'2026-11-08')

class DowngradeTests(unittest.TestCase):
    def setUp(self):
        self.helper=fixture_module.RestoreTests();self.helper.setUp();self.addCleanup(self.helper.doCleanups)
    def prepare(self,**kw):return d.prepare_downgrade(self.helper.plan(),probe=lambda:self.helper.backend,observer=self.helper.observer,**kw)
    def test_manual_current_is_never_observed_claim(self):
        result=d.assess_downgrade('16.6.1','17.0','user-entered');self.assertFalse(result['verified_downgrade']);self.assertEqual(result['direction'],'OLDER_SELECTED')
    def test_unknown_current_still_signed_erase_route(self):
        session=self.prepare();self.assertEqual(session.intent,'downgrade-erase');self.assertEqual(dict(session.version_context)['direction'],'UNKNOWN_CURRENT_VERSION')
    def test_user_acceptance_is_not_consent(self):
        session=self.prepare();self.helper.runner.assert_not_called()
        with self.assertRaises(r.RestoreError):r.execute_erase(session,None,runner=self.helper.runner)
    def test_keep_preference_never_auto_switched(self):
        with self.assertRaises(r.RestoreError):d.prepare_downgrade(self.helper.plan(preference='keep'))
    def test_same_or_newer_not_downgrade(self):
        for version in ('99.0','98.0'):
            with self.assertRaises(r.RestoreError):self.prepare(current_version=version,current_source='user-entered')
    def test_beta_current_refused(self):
        with self.assertRaises(r.RestoreError):self.prepare(current_version='99.1 beta',current_source='user-entered')
    def test_actual_execution_adapter_mocked_and_downgrade_bound(self):
        s=self.prepare(current_version='99.1',current_source='user-entered');c=r.consent_for(s,r.confirmation_text(s))
        result=r.execute_erase(s,c,runner=self.helper.runner,observer=self.helper.observer,hasher=lambda p:'a'*64)
        self.assertEqual(result['operation'],'downgrade-erase');self.assertIn('--erase',self.helper.runner.call_args.args[0]);self.assertIn('DOWNGRADE ERASE',r.confirmation_text(s))
    def test_changing_mode_context_invalidates_consent(self):
        s=self.prepare();c=r.consent_for(s,r.confirmation_text(s));s.version_context=(('changed','yes'),)
        with self.assertRaises(r.RestoreError):r.execute_erase(s,c,runner=self.helper.runner)
    def test_observed_provenance_requires_evidence(self):
        with self.assertRaises(r.RestoreError):self.prepare(current_version='99.1',current_source='observed-bound')
    def test_unknown_target_fails_exact_preflight(self):
        with self.assertRaises(r.RestoreError):d.prepare_downgrade(self.helper.plan(target=replace(self.helper.target,hardware_model='')))
    def test_linked_observed_current_matches_ecid(self):
        evidence=a.Observation('1'*40,'iPhone99,1','syntheticap','99.1','SYNTHETIC','Unactivated',ecid=17)
        s=self.prepare(current_version='99.1',current_source='user-entered',evidence=evidence)
        self.assertEqual(dict(s.version_context)['verified_downgrade'],'True')
    def test_mismatched_or_stale_evidence_is_unverified(self):
        for ecid,age in ((18,0),(17,301)):
            evidence=a.Observation('1'*40,'iPhone99,1','syntheticap','99.1','SYNTHETIC','Unactivated',ecid=ecid,observed_at=time.monotonic()-age)
            s=self.prepare(current_version='99.1',current_source='user-entered',evidence=evidence)
            self.assertEqual(dict(s.version_context)['verified_downgrade'],'False')

class ServiceGuiTests(unittest.TestCase):
    def test_new_controls_fixed_commands_and_default_no_execution(self):
        from PySide6.QtWidgets import QApplication
        from openfonerecover.gui import MainWindow
        app=QApplication.instance() or QApplication([]);window=MainWindow(auto_refresh=False)
        try:
            self.assertEqual(window.tabs.count(),7);self.assertFalse(window.services_view.run_button.isEnabled())
            self.assertIn('FIXED TERMINAL',window.services_view.output.toPlainText());self.assertEqual(window.firmware_view.preference.currentData(),'keep')
            window.firmware_view.operation_mode.setCurrentIndex(1);self.assertEqual(window.firmware_view.preference.currentData(),'keep')
            self.assertFalse(window.firmware_view.execute_button.isEnabled())
        finally:window.close();app.processEvents()
    def test_activation_target_change_invalidates_prepared_session(self):
        from PySide6.QtWidgets import QApplication
        from openfonerecover.gui import MainWindow
        app=QApplication.instance() or QApplication([]);window=MainWindow(auto_refresh=False)
        try:
            window.services_view.session=Mock();window.services_view.invalidate();self.assertIsNone(window.services_view.session);self.assertFalse(window.services_view.run_button.isEnabled())
        finally:window.close();app.processEvents()
    def test_activation_close_never_cancels_active_backend(self):
        from PySide6.QtWidgets import QApplication
        from openfonerecover.gui import MainWindow
        app=QApplication.instance() or QApplication([]);window=MainWindow(auto_refresh=False);worker=Mock();worker.isRunning.return_value=True
        try:
            window._worker=worker;window._kind='activation retry';event=Mock();window.closeEvent(event)
            worker.cancel.set.assert_not_called();event.ignore.assert_called_once()
        finally:window._worker=None;window.close();app.processEvents()
    def test_impossible_device_ios_pair_unknown(self):
        result=check_compatibility('iPhone8,1',0x8000,'16.6.1','20G81','Linux','dfu',date(2026,11,8))
        self.assertTrue(all(x['status']=='UNKNOWN' for x in result['results']))
    def test_secure_source_patch_turns_on_tls_not_off(self):
        patchtext=(Path(__file__).resolve().parent.parent/'packaging/native/secure_activation_patch.py').read_text()
        self.assertIn('CURLOPT_SSL_VERIFYPEER, 1L',patchtext);self.assertIn('CURLOPT_SSL_VERIFYHOST, 2L',patchtext);self.assertIn('CURLOPT_FOLLOWLOCATION, 0L',patchtext)
        self.assertIn('CURLSSLOPT_NATIVE_CA',patchtext)
        tsstext=(Path(__file__).resolve().parent.parent/'packaging/native/secure_tss_patch.py').read_text();self.assertIn('CURLOPT_SSL_VERIFYPEER, 1L',tsstext)
