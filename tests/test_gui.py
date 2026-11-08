import importlib.util
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
HAS_QT=importlib.util.find_spec('PySide6') is not None
if HAS_QT:
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from openfonerecover.gui import MainWindow
    from openfonerecover.fixture import create_fixture


@unittest.skipUnless(HAS_QT,'optional Qt not installed')
class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.base/'synthetic'
        self.ids=create_fixture(self.root)
        self.window=MainWindow(auto_refresh=False)
        self.errors=[]
        self.window._show_error=self.errors.append
        self.window.show();self.app.processEvents()

    def tearDown(self):
        self.wait_idle()
        self.window.close();self.app.processEvents()

    def wait_idle(self,timeout=8):
        end=time.monotonic()+timeout
        while self.window._worker is not None and time.monotonic()<end:
            self.app.processEvents();time.sleep(.005)
        self.app.processEvents()
        self.assertIsNone(self.window._worker,'worker did not finish')

    def test_tabs_no_demo_devices(self):
        self.assertEqual(self.window.tabs.count(),7)
        self.assertEqual(self.window.device_model.rowCount(),0)

    def test_background_load_search_select_export(self):
        self.assertTrue(self.window.load_backup(self.root))
        self.wait_idle()
        self.assertEqual(self.window.inventory.rowCount(),2)
        self.window.search.setText('NOTE');self.app.processEvents()
        self.assertEqual(self.window.proxy.rowCount(),1)
        self.window.files_table.selectRow(0)
        row=self.window.proxy.mapToSource(self.window.files_table.selectionModel().selectedRows()[0]).row()
        fid=self.window.inventory.records[row].file_id
        self.assertTrue(self.window.export_ids([fid],self.base/'export'))
        self.wait_idle()
        self.assertTrue((self.base/'export'/(fid+'.bin')).is_file())
        self.assertIn('Export complete',self.window.status.text())
        self.assertFalse(self.errors)

    def test_error_keeps_widget_alive(self):
        self.window.load_backup(self.base/'missing')
        self.wait_idle()
        self.assertTrue(self.errors)
        self.assertTrue(self.window.choose_button.isEnabled())

    def test_refresh_and_details(self):
        response={'status':'no_devices','devices':[],'detail':'No devices from mocked backend'}
        with patch('openfonerecover.gui.scan_no_backup',return_value={'normal_usb':response,'recovery_query':{'status':'not_accessible','observation':None}}):
            self.window.refresh_devices();self.wait_idle()
        self.assertEqual(self.window.device_model.rowCount(),0)
        self.assertIn('no_devices',self.window.status.text())

    def test_event_loop_responsive_and_close_waits(self):
        started=[]
        def work(cancel,progress):
            started.append(True)
            while not cancel.wait(.01):pass
            return []
        self.window._start('test cancellation',work)
        ticks=[]
        QTimer.singleShot(10,lambda:ticks.append(True))
        end=time.monotonic()+1
        while not ticks and time.monotonic()<end:
            self.app.processEvents();time.sleep(.005)
        self.assertTrue(ticks)
        self.assertTrue(started)
        self.window.close()
        self.wait_idle()
        self.assertFalse(self.window.isVisible())

    def test_reject_second_parallel_job(self):
        def work(cancel,progress):
            cancel.wait(.1);return []
        self.assertTrue(self.window._start('one',work))
        self.assertFalse(self.window._start('two',work))
        self.window.cancel_operation();self.wait_idle()


@unittest.skipUnless(HAS_QT,'optional Qt not installed')
class PlannerGuiTests(unittest.TestCase):
    setUpClass = classmethod(GuiTests.setUpClass.__func__)
    setUp = GuiTests.setUp
    tearDown = GuiTests.tearDown
    wait_idle = GuiTests.wait_idle
    def test_plan_selection_erase_warning(self):
        index=self.window.plan_condition.findData('passcode_disabled')
        self.window.plan_condition.setCurrentIndex(index)
        self.window.plan_owner.setCurrentIndex(self.window.plan_owner.findData('yes'))
        self.window.generate_plan()
        text=self.window.plan_text.toPlainText()
        self.assertIn('ERASE RISK',text)
        self.assertIn('STOP BEFORE ERASING',text)
        self.assertIn('Lock status verified: NO',text)
        self.assertIsNone(self.window._worker)

    def test_recovery_query_display_no_lock_inference(self):
        response={'status':'not_accessible','observation':None,'detail':'No inference','device_changes_performed':False}
        with patch('openfonerecover.gui.scan_no_backup',return_value={'normal_usb':{'status':'no_devices','devices':[]},'recovery_query':response}):
            self.window.refresh_recovery_info();self.wait_idle()
        self.assertIn('lock status unknown',self.window.status.text())
        self.assertIn('not_accessible',self.window.device_detail.toPlainText())
        self.assertEqual(self.window.device_model.rowCount(),0)


@unittest.skipUnless(HAS_QT,'optional Qt not installed')
class FirmwareGuiTests(unittest.TestCase):
    setUpClass = classmethod(GuiTests.setUpClass.__func__)
    setUp = GuiTests.setUp
    tearDown = GuiTests.tearDown
    wait_idle = GuiTests.wait_idle
    def fixture(self):
        from openfonerecover.firmware_fixture import create_firmware_fixture
        p=self.base/'SYNTHETIC.ipsw';create_firmware_fixture(p)
        self.window.firmware_view.path.setText(str(p));return p
    def test_default_keep_selection_never_actions(self):
        view=self.window.firmware_view
        self.assertEqual(view.preference.currentData(),'keep')
        with patch('subprocess.run') as runner:
            self.fixture();self.assertIsNone(self.window._worker);runner.assert_not_called()
        self.assertIsNone(view.plan);self.assertFalse(view.recheck_button.isEnabled())
    def test_background_preflight_and_rehash(self):
        self.fixture();view=self.window.firmware_view
        self.assertTrue(view.prepare());self.wait_idle()
        self.assertIsNotNone(view.plan);self.assertEqual(view.plan.compatibility,'INCOMPLETE')
        self.assertIn('BLOCKED',view.output.toPlainText());self.assertTrue(view.recheck_button.isEnabled())
        self.assertTrue(view.recheck());self.wait_idle()
        self.assertIn('unchanged',self.window.status.text())
        self.assertFalse(self.errors)
    def test_edits_invalidate_prepared_plan_and_consent(self):
        self.fixture();view=self.window.firmware_view;view.prepare();self.wait_idle()
        view.preference.setCurrentIndex(1)
        self.assertIsNone(view.plan);self.assertFalse(view.recheck_button.isEnabled())
        self.assertIn('invalidated',view.output.toPlainText())
    def test_target_provenance_no_pnp_exact_identity(self):
        view=self.window.firmware_view
        view.set_devices([{'backend':'Windows PnP','product_type':'','identifier':'USB\\VID_05AC&TEST'}])
        self.assertEqual(view.target.count(),1)
        view.set_devices([{'backend':'libimobiledevice','product_type':'SyntheticPhone99,1','identifier':'PRIVATE-ID','ios_version':'99.0'}])
        self.assertEqual(view.target.count(),2);view.target.setCurrentIndex(1)
        self.assertFalse(view.product.isEnabled());self.fixture();view.prepare();self.wait_idle()
        self.assertEqual(view.plan.target.source,'observed-libimobiledevice')
        self.assertEqual(view.plan.compatibility,'INCOMPLETE')
        self.assertNotIn('PRIVATE-ID',view.output.toPlainText())
    def test_recovery_observation_local_match_only(self):
        view=self.window.firmware_view
        view.add_recovery({'product_type':'SyntheticPhone99,1','hardware_model':'syntheticap','chip_id':'0x1234','board_id':'0x02','ecid':'PRIVATE'})
        view.target.setCurrentIndex(1);self.fixture();view.prepare();self.wait_idle()
        self.assertEqual(view.plan.compatibility,'LOCAL_METADATA_MATCH_ONLY')
        self.assertEqual(view.plan.execution,'BLOCKED');self.assertNotIn('PRIVATE',view.output.toPlainText())
    def test_stale_worker_result_discarded(self):
        from openfonerecover.firmware import inspect_ipsw as real
        self.fixture();view=self.window.firmware_view
        def slow(*args,**kwargs):
            time.sleep(.03);return real(*args,**kwargs)
        with patch('openfonerecover.firmware_gui.inspect_ipsw',side_effect=slow):
            view.prepare();view.product.setText('iPhone99,9');self.wait_idle()
        self.assertIsNone(view.plan);self.assertIn('discarded',self.window.status.text())
    def test_firmware_close_cancellation_and_responsiveness(self):
        self.fixture();view=self.window.firmware_view
        def slow(path,cancel,progress):
            from openfonerecover.firmware import FirmwareCancelled
            while not cancel.wait(.01):pass
            raise FirmwareCancelled('Cancelled with no device action')
        with patch('openfonerecover.firmware_gui.inspect_ipsw',side_effect=slow):
            view.prepare();ticks=[];QTimer.singleShot(5,lambda:ticks.append(True))
            end=time.monotonic()+1
            while not ticks and time.monotonic()<end:self.app.processEvents();time.sleep(.002)
            self.assertTrue(ticks);self.window.close();self.wait_idle()
        self.assertIsNone(view.plan);self.assertFalse(self.window.isVisible())
    def test_multi_gigabyte_progress_does_not_overflow_qt(self):
        self.window._progress(5*1024**3,10*1024**3)
        self.assertEqual(self.window.progress.maximum(),10000)
        self.assertEqual(self.window.progress.value(),5000)
    def test_failed_recheck_invalidates_plan(self):
        p=self.fixture();view=self.window.firmware_view;view.prepare();self.wait_idle()
        p.write_bytes(p.read_bytes()+b'tamper');view.recheck();self.wait_idle()
        self.assertIsNone(view.plan);self.assertTrue(self.errors)

@unittest.skipUnless(HAS_QT,'optional Qt not installed')
class NoBackupGuiTests(unittest.TestCase):
    setUpClass = classmethod(GuiTests.setUpClass.__func__)
    setUp = GuiTests.setUp
    tearDown = GuiTests.tearDown
    wait_idle = GuiTests.wait_idle
    def test_prominent_no_backup_and_raised_buttons(self):
        self.assertEqual(self.window.tabs.tabText(0),'Home')
        self.assertEqual(self.window.no_backup_view.preference.currentData(),'keep')
        self.assertIn('border-bottom: 4px',self.window.styleSheet())
        self.assertIn('QPushButton:focus',self.window.styleSheet())
    def test_single_click_async_no_device(self):
        view=self.window.no_backup_view
        report={'normal_usb':{'status':'no_devices','devices':[],'detail':'No visible device (mock)'},'recovery_query':{'status':'missing_dependency','observation':None},'notice':'No backup needed; no actions'}
        with patch('openfonerecover.no_backup_gui.scan_no_backup',return_value=report) as scan:
            view.scan.click();self.wait_idle();scan.assert_called_once()
        self.assertIn('no_devices',view.summary.text());self.assertEqual(self.window.device_model.rowCount(),0)
        self.assertIn('no backup',self.window.status.text())
    def test_erase_preference_transfers_not_execution(self):
        view=self.window.no_backup_view;view.preference.setCurrentIndex(1);view.open_firmware()
        self.assertEqual(self.window.firmware_view.preference.currentData(),'erase')
        self.assertEqual(self.window.firmware_view.backup.currentData(),'unknown')
        self.assertIsNone(self.window.firmware_view.plan);self.assertIsNone(self.window._worker)
