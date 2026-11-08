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
        assert window.tabs.count()==7 and window.device_model.rowCount()==0
        assert not window.firmware_view.execute_button.isEnabled()
        from openfonerecover.restore import sanitized_event,REQUIRED
        assert '--variant' in REQUIRED and 'SECRET' not in sanitized_event('ECID SECRET')
        with tempfile.TemporaryDirectory() as folder:
            report=inspect_ipsw(create_firmware_fixture(Path(folder)/'synthetic.ipsw'))
            assert prepare_recovery(report).execution=='BLOCKED'
        from openfonerecover.activation import native_directory,probe_activation
        bundled=(native_directory()/'PROVENANCE.json').is_file()
        versions={}
        if bundled:
            native=probe_activation()
            from openfonerecover.restore import probe_backend,read_tool
            restore=probe_backend() # safe --version/--help only, NEVER device lookup
            expected=json.loads((native_directory()/'PROVENANCE.json').read_text())['versions']
            for name in ('ideviceinfo','idevice_id','irecovery','idevicerestore','ideviceactivation','ideviceenterrecovery'):
                result=read_tool([str(native_directory()/(name+'.exe')),'--version'],8)
                if result.returncode or result.stdout.strip()!=expected[name]:raise RuntimeError('Installed native version probe mismatch: '+name)
                versions[name]=result.stdout.strip()
        queries={}
        if bundled:
            from openfonerecover.devices import discover
            from openfonerecover.recovery_info import query_recovery
            visible=discover();recovery=query_recovery()
            if visible.get('devices') or recovery.get('observation'):raise RuntimeError('CI unexpectedly observes a device; refusing test assumptions')
            queries={'normal_status':visible.get('native',visible)['status'],'pnp_status':visible.get('pnp',{}).get('status','not queried'),'recovery_status':recovery['status'],'device_count':0,'query_commands':['idevice_id -l','irecovery -q'],'pairing_or_mode_change':False}
        report={'version':__version__,'platform':sys.platform,'gui_constructed_rendered':True,'tabs':7,'synthetic_preflight':True,'device_operations':False,'physical_device_tested':False,'experimental_erase_controls_constructed':True,'native_restore_backend_bundled':bundled,'activation_controls_constructed':hasattr(window,'services_view'),'device_query_performed':bundled,'read_only_no_device_queries':queries,'cwd_contains_spaces':' ' in str(Path.cwd()),'source_checkout_visible':(Path.cwd()/'.git').exists(),'native_version_observations':versions,'native_security_profile':'ofr-tls-apple-2' if bundled else None,'native_tools_hashes_verified':len(native.files) if bundled else 0}
        window.close();app.processEvents()
        Path(sys.argv[2]).write_text(json.dumps(report,indent=2));return 0
    from openfonerecover.gui import run
    return run()

if __name__=='__main__':raise SystemExit(main())
