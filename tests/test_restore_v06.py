"""Synthetic/mocked operation tests ONLY: no restore or native USB command is run."""
from dataclasses import replace
import io
from pathlib import Path
import plistlib
import subprocess
import tempfile
from threading import Event
import time
import unittest
from unittest.mock import Mock,patch
import zipfile
from openfonerecover import restore as r
from openfonerecover.firmware import inspect_ipsw,prepare_recovery,DeviceIdentity,FirmwareError
from openfonerecover.firmware_fixture import synthetic_manifest

class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'SYNTHETIC-NOT-REAL-FIRMWARE.ipsw'
        self.manifest=synthetic_manifest();self.manifest['SupportedProductTypes']=['iPhone99,1']
        for identity in self.manifest['BuildIdentities']:
            identity['ApChipID']=0x8000
            identity['Manifest']={'OS':{'Info':{'Path':'synthetic.dmg'}}}
        self.write()
        self.target=DeviceIdentity('iPhone99,1','syntheticap',0x8000,2,source='observed-libirecovery',identifier='0x0000000000000011',identifier_kind='ECID')
        self.backend=r.Backend('/mock/idevicerestore','a'*64,'idevicerestore 1.1.0 (libirecovery 1.3.1, libtatsu 1.0.4)','/mock/irecovery','a'*64)
        self.observer=Mock(return_value=(self.target,'recovery'));self.runner=Mock(return_value=0)
    def write(self):
        with zipfile.ZipFile(self.path,'w') as z:
            z.writestr('BuildManifest.plist',plistlib.dumps(self.manifest));z.writestr('synthetic.dmg',b'NOT REAL FIRMWARE. NEVER FLASH.')
    def plan(self,**kw):return prepare_recovery(inspect_ipsw(self.path),kw.pop('target',self.target),kw.pop('preference','erase'),**kw)
    def session(self,plan=None):return r.prepare_erase(plan or self.plan(),probe=lambda:self.backend,observer=self.observer)
    def run_session(self,session=None,consent=None,**kw):
        session=session or self.session();consent=consent or r.consent_for(session,r.confirmation_text(session))
        return r.execute_erase(session,consent,runner=self.runner,observer=self.observer,hasher=lambda path:'a'*64,**kw)
    def test_real_argv_but_mock_runner_only(self):
        result=self.run_session();argv=self.runner.call_args.args[0]
        self.assertEqual(result['status'],'BACKEND_COMPLETED');self.assertEqual(argv,[self.backend.path,'--ecid',self.target.identifier,'--erase','--variant',r.ERASE_VARIANT,'--no-input','--plain-progress','--logfile','NONE',str(self.path.resolve())])
        self.assertEqual(result['phone_usability'],'NOT VERIFIED')
    def test_prepare_has_no_restore_action(self):self.session();self.runner.assert_not_called()
    def test_keep_never_falls_back(self):
        with self.assertRaisesRegex(r.RestoreError,'Keep My Data'):self.session(self.plan(preference='keep'))
        self.runner.assert_not_called()
    def test_manual_identity_rejected(self):
        with self.assertRaises(r.RestoreError):self.session(self.plan(target=replace(self.target,source='user-entered')))
    def test_missing_consent(self):
        with self.assertRaises(r.RestoreError):r.execute_erase(self.session(),None,runner=self.runner)
        self.runner.assert_not_called()
    def test_bad_acknowledgement(self):
        with self.assertRaises(r.RestoreError):r.consent_for(self.session(),'yes erase')
    def test_ack_names_target_hash_build_and_loss(self):
        text=r.confirmation_text(self.session())
        for value in (self.target.product_type,self.target.identifier,self.plan().firmware.sha256,'BUILD','WITHOUT A BACKUP','ACTIVATION LOCK MAY REMAIN'):self.assertIn(value,text)
    def test_wrong_session_consent(self):
        one=self.session();two=self.session()
        with self.assertRaises(r.RestoreError):self.run_session(two,r.consent_for(one,r.confirmation_text(one)))
        self.runner.assert_not_called()
    def test_replay_rejected(self):
        s=self.session();c=r.consent_for(s,r.confirmation_text(s));self.run_session(s,c)
        with self.assertRaises(r.RestoreError):self.run_session(s,c)
        self.assertEqual(self.runner.call_count,1)
    def test_expired_session(self):
        s=self.session();s.created-=301
        with self.assertRaises(r.RestoreError):r.consent_for(s,r.confirmation_text(s))
    def test_expired_consent(self):
        s=self.session();c=r.consent_for(s,r.confirmation_text(s))
        with self.assertRaises(r.RestoreError):self.run_session(s,replace(c,created=c.created-301))
        self.runner.assert_not_called()
    def test_tampered_firmware(self):
        s=self.session();self.path.write_bytes(self.path.read_bytes()+b'changed')
        with self.assertRaises(FirmwareError):self.run_session(s)
        self.runner.assert_not_called()
    def test_changed_target(self):
        s=self.session();self.observer.return_value=(replace(self.target,identifier='0x22'),'recovery')
        with self.assertRaises(r.RestoreError):self.run_session(s)
        self.runner.assert_not_called()
    def test_changed_board(self):
        s=self.session();self.observer.return_value=(replace(self.target,board_id=3),'recovery')
        with self.assertRaises(r.RestoreError):self.run_session(s)
        self.runner.assert_not_called()
    def test_changed_mode(self):
        s=self.session();self.observer.return_value=(self.target,'dfu')
        with self.assertRaises(r.RestoreError):self.run_session(s)
        self.runner.assert_not_called()
    def test_changed_backend(self):
        s=self.session();c=r.consent_for(s,r.confirmation_text(s))
        with self.assertRaises(r.RestoreError):r.execute_erase(s,c,runner=self.runner,hasher=lambda p:'b'*64)
        self.runner.assert_not_called()
    def test_cancellation_before_launch(self):
        event=Event();event.set()
        with self.assertRaises(FirmwareError):self.run_session(cancel=event)
        self.runner.assert_not_called()
    def test_nonzero_not_success(self):
        self.runner.return_value=23
        self.assertEqual(self.run_session()['status'],'BACKEND_FAILED')
    def test_callback_failure_does_not_abort_active_runner(self):
        def runner(argv,event):event('sanitized');return 0
        self.runner.side_effect=runner
        def event(text):
            if text=='sanitized':raise RuntimeError('UI failure')
        self.assertEqual(self.run_session(on_event=event)['returncode'],0)
    def test_duplicate_model_variant_different_chip_refused(self):
        extra=dict(self.manifest['BuildIdentities'][1]);extra['ApChipID']=0x8001
        self.manifest['BuildIdentities'].append(extra);self.write()
        with self.assertRaises(r.RestoreError):self.session()
    def test_unsafe_manifest_path_rejected(self):
        self.manifest['BuildIdentities'][0]['Manifest']['OS']['Info']['Path']='../outside';self.write()
        with self.assertRaises(r.RestoreError):self.session()
    def test_missing_payload_rejected(self):
        self.manifest['BuildIdentities'][0]['Manifest']['OS']['Info']['Path']='missing.dmg';self.write()
        with self.assertRaises(r.RestoreError):self.session()
    def test_metadata_only_no_execution(self):
        for i in self.manifest['BuildIdentities']:i.pop('Manifest')
        self.write()
        with self.assertRaises(r.RestoreError):self.session()
    def test_ecid_validation(self):
        for value in ('','0','0x0','0x123;evil','--custom','123','0x'+'f'*17):
            with self.subTest(value=value),self.assertRaises(r.RestoreError):r.canonical_ecid(value)
    def test_observation_missing_and_unknown(self):
        for data in ({},{'mode':'wtf'},{'mode':'port_dfu'},{'mode':'unknown'}):
            with self.assertRaises(r.RestoreError):r.target_from_observation(data)
    def test_observe_uses_exact_ecid_readonly_flags(self):
        text='MODE: Recovery\nPRODUCT: iPhone99,1\nMODEL: syntheticap\nCPID: 0x8000\nBDID: 0x2\nECID: 0x11\n'
        with patch.object(r,'_run',return_value=subprocess.CompletedProcess([],0,text,'')) as runner:
            target,mode=r.observe_target('0x11',self.backend)
        self.assertEqual(target,self.target);self.assertEqual(runner.call_args.args[0],[self.backend.query_path,'-i',self.target.identifier,'-q'])
    def test_no_device_and_malformed_query(self):
        for result in (subprocess.CompletedProcess([],1,'','USB error'),subprocess.CompletedProcess([],0,'not a query','')):
            with patch.object(r,'_run',return_value=result),self.assertRaises(ValueError):r.observe_target('0x11',self.backend)
    def test_timeout_error_redacts_ecid(self):
        with patch.object(r,'_run',side_effect=subprocess.TimeoutExpired(['ECID-PRIVATE'],1)),self.assertRaises(r.RestoreError) as cm:r.observe_target('0x11',self.backend)
        self.assertNotIn('ECID-PRIVATE',str(cm.exception))
    def test_version_contract_refuses_old_backend(self):
        with patch.object(r,'tool',return_value='/mock'),patch.object(r,'file_hash',return_value='a'*64),patch.object(r,'_run',return_value=subprocess.CompletedProcess([],0,'idevicerestore 1.0.0','')),self.assertRaises(r.RestoreError):r.probe_backend(verify_profile=lambda:None)
    def test_capability_probe_only_safe_version_help(self):
        responses=[subprocess.CompletedProcess([],0,self.backend.version,''),subprocess.CompletedProcess([],0,'\n'.join(flag+' VALUE' for flag in r.REQUIRED),'')]
        with patch.object(r,'tool',side_effect=[self.backend.path,self.backend.query_path]),patch.object(r,'file_hash',return_value='a'*64),patch.object(r,'_run',side_effect=responses) as runner:
            self.assertEqual(r.probe_backend(verify_profile=lambda:None),self.backend)
        self.assertEqual([c.args[0][1:] for c in runner.call_args_list],[['--version'],['--help']])
    def test_sanitized_output_no_private_values(self):
        private='ECID: 0x123456789abcdef0 serial SECRET /home/name/path'
        self.assertNotIn('SECRET',r.sanitized_event(private));self.assertNotIn('0x',r.sanitized_event(private))
        self.assertEqual(r.sanitized_event('progress: 2 0.5'),'Backend step 2 progress 50%')
    def test_real_process_lifecycle_mocked_no_shell_timeout_kill(self):
        process=Mock();process.stdout=io.BytesIO(b'ECID SECRET\nprogress: 2 0.5\n');process.wait.side_effect=[KeyboardInterrupt(),0]
        with patch.object(r.subprocess,'Popen',return_value=process) as popen:
            self.assertEqual(r.run_backend(['/mock/idevicerestore','--erase',str(self.path)],lambda text:None,prelaunch=lambda:None),0)
        args=popen.call_args.args[0];kw=popen.call_args.kwargs
        self.assertIn('--cache-path',args);self.assertFalse(kw['shell']);self.assertEqual(kw['stdin'],subprocess.DEVNULL)
        self.assertNotIn('timeout',kw);process.kill.assert_not_called();process.terminate.assert_not_called()
    def test_cli_run_refuses_noninteractive_before_backend(self):
        from openfonerecover.cli import main
        with patch('sys.stdin.isatty',return_value=False),patch.object(r,'probe_backend') as backend,patch('sys.stderr',new_callable=io.StringIO):
            self.assertEqual(main(['restore-run',str(self.path),'--ecid','0x11']),2)
        backend.assert_not_called()
    def test_hostile_numeric_progress_is_not_exception(self):
        for text in ('progress: 2 '+'9'*8000,'progress: 2 99999999.99','progress: 2 2.0','progress: 2 0.0'):
            self.assertIsInstance(r.sanitized_event(text),str)
    def test_gui_controls_confirmation_and_input_invalidation(self):
        from PySide6.QtWidgets import QApplication
        from openfonerecover.gui import MainWindow
        app=QApplication.instance() or QApplication([]);window=MainWindow(auto_refresh=False)
        try:
            view=window.firmware_view;self.assertFalse(view.execute_button.isEnabled())
            s=self.session();view.plan=s.plan;view.erase_session=s;view.busy(False)
            self.assertTrue(view.execute_button.isEnabled())
            with patch('openfonerecover.firmware_gui.QInputDialog.getMultiLineText',return_value=('',False)),patch('openfonerecover.firmware_gui.execute_erase') as execute:
                self.assertFalse(view.confirm_erase());execute.assert_not_called()
            view.invalidate();self.assertIsNone(view.erase_session);self.assertFalse(view.execute_button.isEnabled())
        finally:window.close();app.processEvents()
    def test_gui_erase_worker_never_cancelled_or_force_closed(self):
        from PySide6.QtWidgets import QApplication
        from openfonerecover.gui import MainWindow
        app=QApplication.instance() or QApplication([]);window=MainWindow(auto_refresh=False)
        fake=Mock();fake.isRunning.return_value=True
        try:
            window._worker=fake;window._kind='erase execution';window.cancel_operation();fake.cancel.set.assert_not_called()
            event=Mock();window.closeEvent(event);event.ignore.assert_called_once();fake.cancel.set.assert_not_called()
        finally:window._worker=None;window.close();app.processEvents()
    def test_gui_async_confirmed_execution_uses_same_real_adapter_mocked(self):
        from PySide6.QtWidgets import QApplication
        from openfonerecover.gui import MainWindow
        app=QApplication.instance() or QApplication([]);window=MainWindow(auto_refresh=False)
        try:
            view=window.firmware_view;s=self.session();view.plan=s.plan;view.erase_session=s
            def execute(session,consent,cancel,event):
                return r.execute_erase(session,consent,cancel,event,runner=self.runner,observer=self.observer,hasher=lambda p:'a'*64)
            with patch('openfonerecover.firmware_gui.QInputDialog.getMultiLineText',return_value=(r.confirmation_text(s),True)),patch('openfonerecover.firmware_gui.execute_erase',side_effect=execute):
                self.assertTrue(view.confirm_erase());deadline=time.monotonic()+5
                while window._worker is not None and time.monotonic()<deadline:app.processEvents();time.sleep(.005)
                self.assertIsNone(window._worker);self.runner.assert_called_once();self.assertIn('BACKEND_COMPLETED',window.status.text())
                self.assertIsNone(view.erase_session)
        finally:
            if window._worker is not None:window._worker.wait(5000);app.processEvents()
            window.close();app.processEvents()
