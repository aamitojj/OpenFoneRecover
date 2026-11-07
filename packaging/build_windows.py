#!/usr/bin/env python3
"""Cross-stage a pinned Windows x64 app; optionally compile NSIS when available.

Only public official lockfile URLs are used. No Windows binaries run during staging.
Requires Python 3.11+, no third-party Python modules. Never overwrites a stage/output.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import struct
import subprocess
import tarfile
import urllib.request
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent.parent
PYSIDE_BINARIES = {'QtCore.pyd','QtGui.pyd','QtWidgets.pyd','pyside6.abi3.dll',
                   'Qt6Core.dll','Qt6Gui.dll','Qt6Widgets.dll'}


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()


def checked_relative(name):
    p=PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:
        raise ValueError('Unsafe archive path')
    return p


def fetch(entry, cache):
    name=entry.get('name') if entry.get('name','').endswith('.tar.xz') else entry['url'].rsplit('/',1)[1]
    path=cache/name
    if not path.exists():
        partial=path.with_suffix(path.suffix+'.partial')
        with urllib.request.urlopen(entry['url'],timeout=60) as r,partial.open('xb') as f:
            total=0
            while chunk:=r.read(1024*1024):
                total+=len(chunk)
                if total>110*1024*1024:raise ValueError('Download exceeds bounded 110 MiB cap')
                f.write(chunk)
        if digest(partial)!=entry['sha256']:raise ValueError('Downloaded hash mismatch: '+name)
        partial.rename(path)
    if digest(path)!=entry['sha256']:raise ValueError('Cached hash mismatch: '+name)
    return path


def unzip(path, target, choose=lambda name:True):
    with ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist())>600*1024*1024:raise ValueError('Archive too large')
        for entry in z.infolist():
            rel=checked_relative(entry.filename)
            if entry.is_dir() or not choose(entry.filename):continue
            if ((entry.external_attr>>16)&0o170000)==0o120000:raise ValueError('Archive symlink refused')
            out=target.joinpath(*rel.parts)
            out.parent.mkdir(parents=True,exist_ok=True)
            with z.open(entry) as src,out.open('xb') as dst:shutil.copyfileobj(src,dst)


def pyside_select(name):
    if '.dist-info/' in name:return True  # retain upstream metadata/licence declarations
    if not name.startswith('PySide6/'):return False
    rel=name[len('PySide6/'):]
    if '/' not in rel and (rel in PYSIDE_BINARIES or rel.endswith('.py')):return True
    if rel.startswith('support/') and rel.endswith('.py'):return True
    return rel=='plugins/platforms/qwindows.dll'


def shiboken_select(name):
    if '.dist-info/' in name:return True
    return name.startswith('shiboken6/') and (name.endswith('.py') or name.endswith('/Shiboken.pyd') or name.endswith('/shiboken6.abi3.dll'))


def source_licenses(archive, target):
    with tarfile.open(archive,'r:xz') as tar:
        for item in tar:
            if not item.isfile():continue
            rel=checked_relative(item.name)
            base=rel.name.lower()
            if not ('/LICENSES/' in '/'+item.name or any(t in base for t in ('license','copying','copyright','notice','qt_attribution')) or base=='ftl.txt'):
                continue
            if item.size>5*1024*1024:raise ValueError('License file unexpectedly large')
            path=target.joinpath(*rel.parts)
            path.parent.mkdir(parents=True,exist_ok=True)
            with tar.extractfile(item) as src,path.open('xb') as dst:shutil.copyfileobj(src,dst)


def pe_machine(path):
    with path.open('rb') as f:
        header=f.read(64)
        if header[:2]!=b'MZ':raise ValueError('Not a PE: '+str(path))
        offset=struct.unpack_from('<I',header,0x3c)[0]
        f.seek(offset);pe=f.read(6)
        if pe[:4]!=b'PE\0\0':raise ValueError('Invalid PE signature')
        return struct.unpack_from('<H',pe,4)[0]


def nsis_escape(s):return s.replace('$','$$').replace('"','$\\"')


def make_uninstall_list(stage, output):
    files=sorted(p.relative_to(stage) for p in stage.rglob('*') if p.is_file())
    dirs=sorted((p.relative_to(stage) for p in stage.rglob('*') if p.is_dir()),key=lambda p:len(p.parts),reverse=True)
    lines=['; Generated exact file list. No recursive directory deletion.']
    for p in files:lines.append('Delete "$INSTDIR\\'+nsis_escape(str(p).replace('/','\\'))+'"')
    for p in dirs:lines.append('RMDir "$INSTDIR\\'+nsis_escape(str(p).replace('/','\\'))+'"')
    output.write_text('\n'.join(lines)+'\n')


def main():
    version_file = (ROOT / "openfonerecover/__init__.py").read_text()
    if '__version__ = "0.2.0"' not in version_file:
        raise SystemExit("Historical v0.2 packaging recipe is disabled for v0.3 source-only release; actual Windows runtime validation remains required.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',required=True,type=Path,help='Isolated build directory; downloads cached here')
    parser.add_argument('--compile',action='store_true',help='Also compile genuine Windows NSIS setup EXE')
    args=parser.parse_args()
    work=args.work.resolve();work.mkdir(parents=True,exist_ok=True)
    cache=work/'downloads';cache.mkdir(exist_ok=True)
    stage=work/'OpenFoneRecover-0.2.0-win-x64'
    if stage.exists():raise SystemExit('Refusing to overwrite an existing stage: '+str(stage))
    stage.mkdir()
    binary_lock=json.loads((ROOT/'packaging/windows-lock.json').read_text())
    source_lock=json.loads((ROOT/'packaging/source-lock.json').read_text())
    for entry in binary_lock['files']:
        archive=fetch(entry,cache)
        select=(lambda _:True) if entry['name']=='CPython' else pyside_select if entry['name']=='PySide6-Essentials' else shiboken_select
        unzip(archive,stage,select)
    # Isolated module paths, no user site/PYTHONPATH or automatic site customizations.
    (stage/'python314._pth').write_text('python314.zip\n.\n',encoding='utf-8')
    (stage/'OFR-BUNDLE.json').write_text(json.dumps({'app':'OpenFoneRecover','version':'0.2.0','target':binary_lock['target']})+'\n')
    (stage/'launch.cmd').write_bytes(b'@echo off\r\nstart "OpenFoneRecover" "%~dp0pythonw.exe" -B -m openfonerecover.desktop\r\n')
    (stage/'console.cmd').write_bytes(b'@echo off\r\n"%~dp0python.exe" -B -m openfonerecover %*\r\n')
    package=stage/'openfonerecover';package.mkdir()
    for path in (ROOT/'openfonerecover').glob('*.py'):shutil.copy2(path,package/path.name)
    for name in ('README.md','LICENSE','THIRD_PARTY_NOTICES.md'):shutil.copy2(ROOT/name,stage/name)
    docs=stage/'docs';docs.mkdir()
    for path in (ROOT/'docs').iterdir():
        if path.suffix in ('.md','.txt','.json'):shutil.copy2(path,docs/path.name)
    shutil.copy2(ROOT/'docs/WINDOWS.md',stage/'WINDOWS.md')
    shutil.copy2(ROOT/'docs/SOURCE-ACCESS.md',stage/'SOURCE-ACCESS.md')
    shutil.copy2(ROOT/'packaging/windows-lock.json',stage/'windows-lock.json')
    shutil.copy2(ROOT/'packaging/source-lock.json',stage/'source-lock.json')
    sources=stage/'third_party_sources';sources.mkdir()
    for entry in source_lock['files']:
        archive=fetch(entry,cache)
        shutil.copy2(archive,sources/archive.name)
        source_licenses(archive,stage/'LICENSES')
    # Every native runtime payload must really be Windows AMD64, never Linux ELF.
    natives=[p for p in stage.rglob('*') if p.suffix.lower() in ('.dll','.pyd','.exe')]
    for p in natives:
        if pe_machine(p)!=0x8664:raise ValueError('Architecture mismatch: '+str(p))
    payload={str(p.relative_to(stage)).replace('\\','/'):{'sha256':digest(p),'bytes':p.stat().st_size}
             for p in sorted(stage.rglob('*')) if p.is_file()}
    (stage/'PAYLOAD-SHA256.json').write_text(json.dumps({'files':payload,'native_amd64_count':len(natives)},indent=2)+'\n')
    uninstall=work/'uninstall-files.nsh';make_uninstall_list(stage,uninstall)
    portable=work/'OpenFoneRecover-0.2.0-win-x64-portable.zip'
    with ZipFile(portable,'x',compression=ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(stage.rglob('*')):
            if path.is_file():z.write(path,stage.name+'/'+str(path.relative_to(stage)))
    print('Portable bundle:',portable,'bytes:',portable.stat().st_size,'sha256:',digest(portable))
    print('Verified AMD64 payload files:',len(natives))
    if args.compile:
        compiler=shutil.which('makensis')
        if compiler is None:raise SystemExit('NSIS makensis compiler unavailable; portable bundle is complete, installer NOT built')
        output=work/'OpenFoneRecover-0.2.0-win-x64-setup.exe'
        if output.exists():raise SystemExit('Refusing to overwrite existing setup')
        subprocess.run([compiler,'-V3','-DPAYLOAD='+str(stage),'-DUNINSTALL_LIST='+str(uninstall),
                        '-DOUTPUT='+str(output),str(ROOT/'packaging/windows.nsi')],check=True)
        if pe_machine(output) not in (0x14c,0x8664):raise ValueError('Invalid installer PE')
        print('Unsigned NSIS installer:',output,'sha256:',digest(output))


if __name__=='__main__':main()
