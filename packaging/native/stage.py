"""Stage verified native DLL closure + sources, NEVER invoke device operations."""
from pathlib import Path
import hashlib,json,re,shutil,subprocess,sys,urllib.request,zipfile
work=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();stage=out/'native-tools';stage.mkdir()
prefix=work/'prefix';sources=work/'sources';licenses=stage/'LICENSES';licenses.mkdir()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def run(args):return subprocess.check_output(args,text=True,encoding='utf-8',errors='strict',timeout=30)
def posix(p):return run(['cygpath','-u',str(p)]).strip()
# Resolve only from our built prefix and official MSYS2 MINGW64. Never arbitrary PATH DLLs.
system=Path(run(['cygpath','-w','/ucrt64/bin']).strip());pending=[]
for name in ('ideviceinfo','idevice_id','irecovery','idevicerestore','ideviceactivation','ideviceenterrecovery'):
 p=prefix/'bin'/f'{name}.exe'
 if not p.is_file():raise RuntimeError('Expected native executable absent: '+str(p))
 shutil.copy2(p,stage/p.name);pending.append(stage/p.name)
packages=set();seen=set()
while pending:
 p=pending.pop()
 if p.name.lower() in seen:continue
 seen.add(p.name.lower())
 text=run(['objdump','-p',str(p)])
 if 'pei-x86-64' not in text:raise RuntimeError('Non-AMD64 native executable/DLL')
 for dll in re.findall(r'DLL Name:\s*(\S+)',text):
  target=stage/dll
  if target.is_file():continue
  candidates=[prefix/'bin'/dll,system/dll]
  source=next((x for x in candidates if x.is_file()),None)
  if source is None:
   # Explicit Windows OS DLLs, not a permissive "missing DLL is probably system" fallback.
   # Wldap32 is the documented Windows LDAP OS library imported by official curl:
   # https://learn.microsoft.com/en-us/windows/win32/api/winldap/nf-winldap-ldap_init
   if dll.lower().startswith(('api-ms-win-','ext-ms-win-')) or dll.lower() in {'kernel32.dll','advapi32.dll','bcrypt.dll','crypt32.dll','gdi32.dll','iphlpapi.dll','msvcrt.dll','ntdll.dll','ole32.dll','oleaut32.dll','rpcrt4.dll','secur32.dll','setupapi.dll','shell32.dll','shlwapi.dll','user32.dll','userenv.dll','version.dll','winmm.dll','ws2_32.dll','normaliz.dll','dnsapi.dll','ucrtbase.dll','cfgmgr32.dll','comdlg32.dll','wldap32.dll'}:continue
   raise RuntimeError('Unresolved non-OS DLL: '+dll)
  shutil.copy2(source,target);pending.append(target)
  if source.parent==system:packages.add(run(['pacman','-Qqo',posix(source)]).strip())
# Retain exact upstream tarballs and patched files/build recipes. Distribution is gated
# on equivalent-access corresponding-source archives for every MSYS2 DLL package.
for repo in (work/'repos.txt').read_text().splitlines():
 name,revision=repo.split();root=work/(name+'-'+revision)
 dest=licenses/name;dest.mkdir()
 for p in root.iterdir():
  if p.is_file() and p.name.upper().startswith(('COPYING','LICENSE','NOTICE','AUTHORS')):shutil.copy2(p,dest/p.name)
 if not list(dest.iterdir()):raise RuntimeError('Missing source licence: '+name)
package_records=[];download_total=0
for package in sorted(packages):
 record=run(['pacman','-Qi',package]);match=re.search(r'^Version\s*:\s*(\S+)',record,re.M);base=run(['pacman','-Si',package]);basematch=re.search(r'^Name\s*:\s*(\S+)',base,re.M)
 if not match or not basematch:raise RuntimeError('Package metadata malformed')
 version=match[1]
 # Source package basename drops architecture-specific prefix; GCC runtime belongs to gcc.
 database=Path(run(['cygpath','-w','/var/lib/pacman/local']).strip())/f'{package}-{version}'/'desc'
 desc=database.read_text();base_record=re.search(r'%BASE%\n([^\n]+)',desc)
 if not base_record:raise RuntimeError('No exact source pkgbase in installed package database: '+package)
 pkgbase=base_record[1].strip()
 url=f'https://repo.msys2.org/mingw/sources/{pkgbase}-{version}.src.tar.zst'
 path=sources/f'{pkgbase}-{version}.src.tar.zst'
 if not path.exists():
  with urllib.request.urlopen(url,timeout=60) as response,path.open('xb') as stream:
   while chunk:=response.read(1024*1024):
    download_total+=len(chunk)
    if download_total>350*1024*1024:raise RuntimeError('Bounded native source budget exceeded; do not distribute incomplete bundle')
    stream.write(chunk)
 licencedir=system.parent/'share/licenses'/package.removeprefix('mingw-w64-ucrt-x86_64-')
 if licencedir.exists():shutil.copytree(licencedir,licenses/package)
 package_records.append({'package':package,'version':version,'source_url':url,'source_sha256':sha(path),'metadata':record})
# Commands below conclusively return before device lookup. No state/activate/restore command.
versions={}
for name,flag in (('ideviceinfo','--version'),('idevice_id','--version'),('irecovery','--version'),('idevicerestore','--version'),('ideviceactivation','--version'),('ideviceenterrecovery','--version')):
 versions[name]=run([str(stage/(name+'.exe')),flag]).strip()
 helptext=run([str(stage/'idevicerestore.exe'),'--help'])
 if name=='idevicerestore' and not all(x in helptext for x in ('--variant','--logfile','--no-input')):raise RuntimeError('Modern restore capability missing')
assert 'ofr-tls-apple-2' in versions['ideviceactivation']
shutil.copytree('packaging/native',sources/'ofr-build-recipe')
modified=sources/'modified-source';modified.mkdir()
pins=json.load(open('packaging/native/pins.json'))
for repo,relative in [('libideviceactivation','src/activation.c'),('libideviceactivation','tools/ideviceactivation.c'),('libtatsu','src/tss.c')]:
 target=modified/repo/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(work/(repo+'-'+pins[repo])/relative,target)
provenance={'security_profile':'ofr-tls-apple-2','pins':json.load(open('packaging/native/pins.json')),'versions':versions,'msys2_dll_packages':package_records,'files':{p.name:sha(p) for p in stage.iterdir() if p.is_file()},'device_operations_tested':False}
(stage/'PROVENANCE.json').write_text(json.dumps(provenance,indent=2))
(stage/'SOURCE-ACCESS.txt').write_text('Native tools: separate programs, GPLv3/LGPL; dynamically replaceable DLLs. Exact source tarballs, patched source and build recipe: native-corresponding-source.zip beside installer at https://github.com/aamitojj/OpenFoneRecover/releases/tag/v0.8.0 . No Apple driver bundled. Do not distribute binaries without equivalent access to this matching source archive. No jailbreak code included.\n')
with zipfile.ZipFile(out/'native-corresponding-source.zip','w',zipfile.ZIP_DEFLATED) as archive:
 for p in sources.rglob('*'):
  if p.is_file():archive.write(p,p.relative_to(sources))
print(json.dumps(provenance,indent=2))
