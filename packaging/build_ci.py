"""Windows-only original build driver. Bounded official source downloads for LGPL."""
from pathlib import Path
import importlib.metadata as metadata
import json,shutil,subprocess,sys,zipfile,hashlib
from build_windows import fetch,source_licenses,pe_machine,digest
ROOT=Path(__file__).resolve().parent.parent

def main():
    if sys.platform!='win32':raise SystemExit('Build on actual Windows only')
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--onedir','--windowed','--noupx','--name','OpenFoneRecover','--paths',str(ROOT),'--specpath','build-ci','--workpath','build-ci/work','--distpath','dist','packaging/windows_entry.py'],cwd=ROOT,check=True)
    stage=ROOT/'dist/OpenFoneRecover';licenses=stage/'LICENSES';licenses.mkdir()
    (stage/'OFR-BUNDLE.json').write_text(json.dumps({'app':'OpenFoneRecover','version':'0.8.1'}))
    for dist in metadata.distributions():
        for f in dist.files or []:
            if any(x in str(f).lower() for x in ('license','copying','notice')) and '.dist-info/' in str(f).replace('\\','/'):
                source=Path(dist.locate_file(f))
                if source.is_file() and source.stat().st_size<5*1024*1024:
                    target=licenses/dist.metadata['Name']/str(f).replace('\\','/').split('.dist-info/',1)[1]
                    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    python_license=Path(sys.base_prefix)/'LICENSE.txt'
    if not python_license.is_file():raise RuntimeError('Python licence missing')
    shutil.copy2(python_license,licenses/'Python-LICENSE.txt')
    for filename in ('README.md','LICENSE','THIRD_PARTY_NOTICES.md'):
        shutil.copy2(ROOT/filename,stage/filename)
    shutil.copy2(ROOT/'docs/WINDOWS-v0.8.1.md',stage/'WINDOWS-INSTALL-AND-LICENSES.md')
    cache=ROOT/'build-ci/downloads';cache.mkdir(parents=True)
    sources=stage/'third_party_sources';sources.mkdir()
    for entry in json.loads((ROOT/'packaging/source-lock.json').read_text())['files']:
        archive=fetch(entry,cache);shutil.copy2(archive,sources/archive.name);source_licenses(archive,licenses)
    # Git-tracked original app/build source, never user's backups/environment.
    subprocess.run(['git','archive','--format=zip','--output',str(stage/'app-source.zip'),'HEAD'],cwd=ROOT,check=True)
    native=ROOT/'native-in/native-tools'
    if native.is_dir():
        record=json.loads((native/'PROVENANCE.json').read_text())
        if record.get('security_profile')!='ofr-tls-apple-2':raise RuntimeError('Unreviewed native security profile')
        for name,value in record['files'].items():
            if Path(name).name!=name or digest(native/name)!=value:raise RuntimeError('Native payload fingerprint mismatch')
        source=ROOT/'native-in/native-corresponding-source.zip'
        if not source.is_file():raise RuntimeError('Native corresponding source absent; refuse distribution')
        shutil.copytree(native,stage/'native-tools')
        shutil.copy2(source,ROOT/'artifacts/native-corresponding-source.zip')
    natives=[p for p in stage.rglob('*') if p.suffix.lower() in ('.exe','.dll','.pyd')]
    for p in natives:
        if pe_machine(p)!=0x8664:raise RuntimeError('Non-AMD64 native runtime payload')
    manifest={'version':'0.8.1','native_amd64_count':len(natives),'files':{str(p.relative_to(stage)).replace('\\','/'):{'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(stage.rglob('*')) if p.is_file()}}
    (stage/'PAYLOAD-SHA256.json').write_text(json.dumps(manifest,indent=2))
    print('Windows AMD64 runtime files verified:',len(natives))
if __name__=='__main__':main()
