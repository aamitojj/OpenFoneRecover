import io
import json
import subprocess
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from openfonerecover.cli import main
from openfonerecover.planner import CONDITIONS, build_plan, format_plan
from openfonerecover.recovery_info import parse_query, query_recovery

SYNTHETIC = 'CPID: 0x8015\nBDID: 0x0c\nECID: 0x0000000000000123\nMODE: Recovery\nPRODUCT: iPhone10,6\nMODEL: d221ap\nNAME: Synthetic registry fixture\n'


class RecoveryTests(unittest.TestCase):
    def test_explicit_recovery_mode_and_identifiers(self):
        d=parse_query(SYNTHETIC)
        self.assertEqual(d['mode'],'recovery')
        self.assertEqual(d['product_type'],'iPhone10,6')
        self.assertEqual(d['ecid'],'0x0000000000000123')
        self.assertIsNone(d['ios_version'])
        self.assertFalse(d['lock_status_verified'])

    def test_dfu_port_dfu_wtf_unknown(self):
        for mode,expected in [('DFU','dfu'),('Port DFU','port_dfu'),('WTF','wtf'),('FutureMode','unknown')]:
            with self.subTest(mode=mode):
                self.assertEqual(parse_query('MODE: '+mode)['mode'],expected)

    def test_no_inferred_mode_from_model_or_pid(self):
        with self.assertRaises(ValueError):parse_query('PRODUCT: iPhone10,6\nCPID: 0x8015')

    def test_unknown_product_remains_unmapped(self):
        d=parse_query('MODE: DFU\nPRODUCT: FutureDevice99,9')
        self.assertEqual(d['product_type'],'FutureDevice99,9')
        self.assertEqual(d['registry_display_name'],'')

    def test_duplicates_and_malformed_fields(self):
        for text in ('MODE: DFU\nMODE: Recovery','MODE: DFU\nECID: nothex','MODE: DFU\nMODEL: ../bad',
                     'MODE: DFU\nNAME: x\x00y','MODE: '+('a'*161)):
            with self.subTest(text=text),self.assertRaises(ValueError):parse_query(text)

    def test_output_size_bounds(self):
        with self.assertRaises(ValueError):parse_query('MODE: DFU\n'+'X'*20000)
        with self.assertRaises(ValueError):parse_query('MODE: DFU\n'+'unknown\n'*129)

    def test_sensitive_extra_fields_not_exposed(self):
        d=parse_query(SYNTHETIC+'SRNM: private\nIMEI: private\nNONC: private\nPWND: unknown\n')
        self.assertNotIn('private',json.dumps(d))
        self.assertNotIn('PWND',d)

    def test_missing_dependency(self):
        with patch('openfonerecover.recovery_info.shutil.which',return_value=None):
            self.assertEqual(query_recovery()['status'],'missing_dependency')

    def test_only_query_command_executed(self):
        result=SimpleNamespace(returncode=0,stdout=SYNTHETIC,stderr='')
        with patch('openfonerecover.recovery_info.shutil.which',return_value='/trusted/irecovery'),patch(
            'openfonerecover.recovery_info._run',return_value=result) as run:
            data=query_recovery()
        self.assertEqual(run.call_args.args[0],['/trusted/irecovery','-q'])
        self.assertEqual(run.call_args.kwargs['timeout'],12)
        self.assertFalse(data['device_changes_performed'])

    def test_connection_error_not_proof_no_device(self):
        result=SimpleNamespace(returncode=1,stdout='',stderr='ERROR: Unable to connect to device')
        with patch('openfonerecover.recovery_info.shutil.which',return_value='irecovery'),patch(
            'openfonerecover.recovery_info._run',return_value=result):
            d=query_recovery()
        self.assertEqual(d['status'],'not_accessible')
        self.assertIsNone(d['observation'])

    def test_timeout_malformed_and_cancel(self):
        with patch('openfonerecover.recovery_info.shutil.which',return_value='irecovery'),patch(
            'openfonerecover.recovery_info._run',side_effect=subprocess.TimeoutExpired('irecovery',12)):
            self.assertEqual(query_recovery()['status'],'error')
        with patch('openfonerecover.recovery_info.shutil.which',return_value='irecovery'),patch(
            'openfonerecover.recovery_info._run',return_value=SimpleNamespace(returncode=0,stdout='bad',stderr='')):
            self.assertEqual(query_recovery()['status'],'error')
        cancel=Event();cancel.set()
        with patch('openfonerecover.recovery_info.shutil.which',return_value='irecovery'),patch(
            'openfonerecover.recovery_info._run') as run:
            self.assertEqual(query_recovery(cancel)['status'],'cancelled')
            run.assert_not_called()


class PlannerTests(unittest.TestCase):
    def test_all_conditions_are_conditional_and_no_actions(self):
        for condition in CONDITIONS:
            with self.subTest(condition=condition):
                p=build_plan(condition,owner='yes')
                self.assertFalse(p['device_actions_executed'])
                self.assertFalse(p['lock_status_verified'])
                self.assertFalse(p['data_preservation_guaranteed'])
                self.assertTrue(p['sources'])
                self.assertIn('planner_only',p['application_action'])

    def test_unknown_context_never_assumed(self):
        p=build_plan()
        self.assertEqual(p['context']['owner_authorized'],'unknown')
        self.assertEqual(p['status'],'authorization_unconfirmed')
        self.assertIn('No unlock/restore', ' '.join(p['guidance']))

    def test_no_authorization(self):
        self.assertEqual(build_plan('mdm',owner='no')['status'],'not_authorized')

    def test_passcode_erase_and_activation_warning(self):
        text=format_plan(build_plan('passcode_disabled',owner='yes',backup='no'))
        self.assertIn('ERASE RISK',text)
        self.assertIn('STOP BEFORE ERASING',text)
        self.assertIn('Activation Lock may remain',text)

    def test_repair_update_not_guaranteed_restore_erases(self):
        for condition in ('boot_loop','recovery_mode','dfu_mode'):
            text=format_plan(build_plan(condition,owner='yes'))
            self.assertIn('Restore reinstalls iOS and erases',text)
            self.assertIn('not guaranteed',text)
            self.assertIn('STOP BEFORE ERASING',text)

    def test_sim_not_carrier_and_never_guess(self):
        text=format_plan(build_plan('sim_pin_puk'))
        self.assertIn('Do not guess',text)
        self.assertIn('permanently lock',text)
        self.assertIn('118228',text)

    def test_carrier_and_mdm_separate_authorities(self):
        self.assertIn('current carrier',' '.join(build_plan('carrier_lock')['guidance']))
        self.assertIn('administrator',' '.join(build_plan('mdm')['guidance']))
        self.assertIn('server-side',' '.join(build_plan('mdm')['guidance']))

    def test_offline_activation_not_assumed(self):
        unknown=format_plan(build_plan('no_cellular_plan'))
        activated=format_plan(build_plan('no_cellular_plan',activated='yes'))
        self.assertIn('Activation is not confirmed',unknown)
        self.assertNotIn('Activation is not confirmed',activated)
        self.assertIn('No activation-free universal',activated)

    def test_no_hardware_repair_guarantee(self):
        text=format_plan(build_plan('hardware_fault'))
        self.assertIn('cannot promise to repair',text)
        self.assertIn('preservation',text)

    def test_invalid_secrets_and_context_rejected(self):
        for kwargs in ({'condition':'all_unlocks'},{'owner':'maybe'},{'backup':True},{'priority':'erase'}, {'model':'x\x00y'},{'ios':'x'*101}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):build_plan(**kwargs)

    def test_priority_selection_is_not_consent_or_device_action(self):
        p=build_plan('passcode_disabled',owner='yes',backup='yes',priority='restore-usability')
        self.assertFalse(p['device_actions_executed'])
        self.assertIn('erases',' '.join(p['guidance']))

    def test_cli_plan_is_local_and_readonly(self):
        with patch('sys.stdout',new_callable=io.StringIO) as output,patch('subprocess.run') as run:
            self.assertEqual(main(['plan','--condition','sim_pin_puk','--owner','yes']),0)
            self.assertFalse(json.loads(output.getvalue())['device_actions_executed'])
            run.assert_not_called()
