"""Frozen entry point: normal GUI, explicit bounded no-device smoke for CI only."""
import json
from pathlib import Path
import sys

def main():
    if len(sys.argv)==3 and sys.argv[1]=='--self-test-report':
        from PySide6.QtWidgets import QApplication
        from openfonerecover.gui import MainWindow
        from openfonerecover import __version__
        from openfonerecover.firmware_fixture import create_firmware_fixture
        from openfonerecover.firmware import inspect_ipsw,prepare_recovery
        import tempfile
        app=QApplication([]);window=MainWindow(auto_refresh=False);window.show();app.processEvents()
        assert window.tabs.count()==6 and window.device_model.rowCount()==0
        with tempfile.TemporaryDirectory() as folder:
            report=inspect_ipsw(create_firmware_fixture(Path(folder)/'synthetic.ipsw'))
            assert prepare_recovery(report).execution=='BLOCKED'
        report={'version':__version__,'platform':sys.platform,'gui_constructed_rendered':True,'tabs':6,'synthetic_preflight':True,'device_operations':False,'physical_device_tested':False}
        window.close();app.processEvents()
        Path(sys.argv[2]).write_text(json.dumps(report,indent=2));return 0
    from openfonerecover.gui import run
    return run()

if __name__=='__main__':raise SystemExit(main())
