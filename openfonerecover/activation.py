"""Read-only activation diagnostics + separately consented normal Apple activation.

Unpatched upstream libideviceactivation disables TLS verification. Execution ONLY
accepts our pinned TLS-verifying/no-redirect native build and its DLL manifest.
"""
from dataclasses import dataclass,field,asdict
import hashlib,json,os
from pathlib import Path
import plistlib,re,subprocess,sys,tempfile,time,uuid
from threading import Lock
from .restore import tool,file_hash,read_tool,RestoreError,require_fresh

ACTIVATION_SOURCE='https://github.com/libimobiledevice/libideviceactivation/blob/9ca1851a499854033bbaf5f1f7c9b13b93cc7c8e/tools/ideviceactivation.c'
APPLE_HELP='https://support.apple.com/en-us/109326'
CARRIER_HELP='https://support.apple.com/en-us/109316'
PROFILE='ofr-tls-apple-2'

@dataclass(frozen=True)
class Observation:
    udid:str=field(repr=False)
    product:str=''
    hardware:str=''
    version:str=''
    build:str=''
    state:str='UNKNOWN'
    sim_status:str='UNKNOWN'
    ecid:int|None=field(default=None,repr=False)
    observed_at:float=field(default_factory=time.monotonic,compare=False)
    chip_id:int|None=None
    board_id:int|None=None
    def public(self):
        data=asdict(self);data.pop('udid');data.pop('observed_at');data.pop('ecid');return data

def udid_value(value):
    if not isinstance(value,str) or not re.fullmatch(r'(?:[A-Fa-f0-9]{40}|[A-Fa-f0-9]{8}-[A-Fa-f0-9]{16})',value):raise RestoreError('Exact normal-mode UDID required; not ECID/serial/PnP identity')
    return value.lower()

def observe(udid,info_tool=None):
    udid=udid_value(udid);binary=info_tool or tool('ideviceinfo')
    result=read_tool([binary,'-u',udid,'-s','-x'],12)
    if result.returncode:raise RestoreError('DEVICE_INACCESSIBLE: no device, driver/service issue or locked/untrusted state; not an Activation Lock diagnosis')
    if len(result.stdout.encode('utf-8'))>1024*1024:raise RestoreError('Metadata response exceeds bound')
    if '<!ENTITY' in result.stdout.upper():raise RestoreError('Unsafe metadata XML')
    try:data=plistlib.loads(result.stdout.encode('utf-8'))
    except Exception:raise RestoreError('MALFORMED_METADATA: expected bounded ideviceinfo plist') from None
    if not isinstance(data,dict) or udid_value(data.get('UniqueDeviceID',''))!=udid:raise RestoreError('Observed identity missing/mismatched; no operation binding established')
    product=data.get('ProductType','');hardware=data.get('HardwareModel','');version=data.get('ProductVersion','');build=data.get('BuildVersion','')
    for value,pattern in ((product,r'(?:iPhone|iPad|iPod)[0-9]{1,3},[0-9]{1,3}'),(hardware,r'[A-Za-z0-9]{1,40}'),(version,r'[0-9]{1,2}(?:\.[0-9]{1,2}){1,2}'),(build,r'[A-Za-z0-9]{1,32}')):
        if not isinstance(value,str) or not re.fullmatch(pattern,value):raise RestoreError('Exact observed product/hardware/version/build unavailable or malformed')
    state=data.get('ActivationState','UNKNOWN')
    if state not in ('Activated','Unactivated','FactoryActivated','SoftActivation','WildcardActivated'):state='UNKNOWN'
    sim=data.get('SIMStatus','UNKNOWN')
    if sim not in ('kCTSIMSupportSIMStatusReady','kCTSIMSupportSIMStatusNotInserted','kCTSIMSupportSIMStatusPINLocked','kCTSIMSupportSIMStatusPUKLocked'):sim='UNKNOWN'
    ecid=data.get('UniqueChipID')
    if not isinstance(ecid,int) or isinstance(ecid,bool) or not 0<ecid<2**64:ecid=None
    chip=data.get('ChipID');board=data.get('BoardId')
    chip=chip if isinstance(chip,int) and not isinstance(chip,bool) and 0<=chip<=0xffffffff else None
    board=board if isinstance(board,int) and not isinstance(board,bool) and 0<=board<=0xffffffff else None
    return Observation(udid,product,hardware.lower(),version,build,state,sim,ecid,chip_id=chip,board_id=board)

def diagnostics(udid,*,observer=None):
    try:
        observation=(observer or observe)(udid)
        return {'status':'OBSERVED','observation':observation.public(),'provenance':'ideviceinfo -u selectedUDID -s -x (no auto-pairing)','activation_lock':'UNKNOWN; ActivationState is not Activation Lock status','carrier_lock':'UNKNOWN; SIM Ready/carrier bundles are not unlock proof','possible_causes':['USB/driver/trust/service prerequisites if inaccessible','Network, Apple server/certificate/setup errors may prevent activation','Account challenge may require owner on-device official flow; not diagnosed from USB'],'sources':[ACTIVATION_SOURCE,APPLE_HELP]}
    except (ValueError,OSError,RuntimeError) as exc:
        return {'status':'UNAVAILABLE','activation_state':'UNKNOWN','reason':str(exc),'activation_lock':'UNKNOWN','carrier_lock':'UNKNOWN','sources':[APPLE_HELP]}

def carrier_guidance(sim_status='UNKNOWN'):
    allowed=('kCTSIMSupportSIMStatusReady','kCTSIMSupportSIMStatusNotInserted','kCTSIMSupportSIMStatusPINLocked','kCTSIMSupportSIMStatusPUKLocked')
    return {'carrier_lock':'UNKNOWN','exposed_sim_status':sim_status if sim_status in allowed else 'UNKNOWN','check':'On the phone: Settings > General > About > Carrier Lock. Only the actual "No SIM restrictions" setting indicates unlocked.','action':'Only your carrier can authorize carrier unlocking. No request or paid lookup is sent. SIM PIN/PUK comes from your SIM/carrier; MDM comes from organization administrator.','source':CARRIER_HELP}

@dataclass(frozen=True)
class ActivationBackend:
    path:str
    info_path:str
    info_hash:str
    version:str
    directory:str
    files:tuple

def native_directory():
    return (Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent.parent)/'native-tools'

def probe_activation():
    directory=native_directory();manifest=directory/'PROVENANCE.json'
    if not manifest.is_file():raise RestoreError('SECURE_ACTIVATION_BACKEND_MISSING: plain upstream disables TLS verification. Requires our reviewed TLS-verifying/no-redirect native build; see docs/UPGRADE-v0.7.md')
    if manifest.stat().st_size>1024*1024:raise RestoreError('Native provenance too large')
    record=json.loads(manifest.read_text())
    if record.get('security_profile')!=PROFILE or record.get('pins',{}).get('libideviceactivation')!='9ca1851a499854033bbaf5f1f7c9b13b93cc7c8e':raise RestoreError('Unreviewed activation provenance')
    files=record.get('files',{})
    if not isinstance(files,dict) or not 2<=len(files)<=200:raise RestoreError('Invalid native DLL/executable manifest')
    for name,digest in files.items():
        if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.(?:exe|dll)',name) or not re.fullmatch(r'[a-f0-9]{64}',digest):raise RestoreError('Unsafe native manifest')
        if file_hash(directory/name)!=digest:raise RestoreError('Native tools/DLL fingerprint mismatch')
    if 'ideviceactivation.exe' not in files or 'ideviceinfo.exe' not in files:raise RestoreError('Required secure activation tools missing')
    path=str(directory/'ideviceactivation.exe');info=str(directory/'ideviceinfo.exe')
    version=read_tool([path,'--version'],8);helptext=read_tool([path,'--help'],8)
    if version.returncode or helptext.returncode or not re.fullmatch(r'ideviceactivation [0-9A-Za-z.+_-]+ ofr-tls-apple-2',version.stdout.strip()) or not all(x in helptext.stdout for x in ('--batch','--udid','activate')):raise RestoreError('Secure activation build/version/help contract mismatch')
    return ActivationBackend(path,info,files['ideviceinfo.exe'],version.stdout.strip(),str(directory),tuple(sorted(files.items())))

@dataclass
class ActivationSession:
    target:Observation
    backend:ActivationBackend
    created:float=field(default_factory=time.monotonic)
    identity:str=field(default_factory=lambda:uuid.uuid4().hex)
    consumed:bool=False
    lock:object=field(default_factory=Lock,repr=False)

@dataclass(frozen=True)
class ActivationConsent:
    identity:str
    binding:str
    created:float

def session_binding(session):return hashlib.sha256(repr((session.target.udid,session.target.public(),session.backend,session.identity)).encode()).hexdigest()
def activation_phrase(session):return 'ACTIVATE '+session.target.product+' UDID '+session.target.udid+' I CONSENT TO SEND DEVICE ACTIVATION DATA TO APPLE'
def activation_consent(session,text):
    if session.consumed or text!=activation_phrase(session):raise RestoreError('Missing, expired or nonmatching separate Apple-data consent')
    require_fresh(session.created,session.created)
    return ActivationConsent(session.identity,session_binding(session),time.monotonic())
def prepare_activation(udid,*,observer=None,probe=None):
    backend=(probe or probe_activation)();target=(observer or observe)(udid,backend.info_path)
    if target.state not in ('Unactivated',):raise RestoreError('Retry only for freshly observed Unactivated state; unknown/already-activated states require official setup diagnostics')
    return ActivationSession(target,backend)

def activation_runner(argv,on_event,*,prelaunch):
    # Fixed normal activation only. No timeout-based process termination. Upstream
    # secure build bounds network requests; batch refuses credential challenges.
    # run_backend is a restore-specific cache wrapper; activation must NOT use it.
    with tempfile.TemporaryDirectory(prefix='ofr-activation-') as work:
        kwargs=dict(stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,shell=False,cwd=work)
        if os.name=='nt':kwargs['creationflags']=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP
        else:kwargs['start_new_session']=True
        prelaunch()
        process=subprocess.Popen(argv,**kwargs);buffer=b'';challenge=False;messages=set()
        while True:
            try:
                chunk=getattr(process.stdout,'read1',process.stdout.read)(1024)
                if not chunk:break
                buffer=(buffer+chunk)[-8192:]
                if b'requires input' in buffer.lower():challenge=True
                message='Owner/setup challenge: complete official on-device Apple flow; app collects NO credentials' if challenge else 'Activation backend responding; raw identifier-bearing output withheld'
                if message not in messages:
                    messages.add(message)
                    try:on_event(message)
                    except Exception:pass
            except KeyboardInterrupt:continue
            except OSError:
                if process.poll() is not None:break
                time.sleep(.2)
        process.stdout.close()
        while True:
            try:code=process.wait();break
            except KeyboardInterrupt:continue
        return {'returncode':code,'challenge':challenge}

def execute_activation(session,consent,*,runner=None,observer=None,hasher=None,on_event=None):
    with session.lock:
        if session.consumed:raise RestoreError('Activation session already consumed')
        session.consumed=True
    def guard():
        if consent is None or consent.identity!=session.identity or consent.binding!=session_binding(session):raise RestoreError('Missing/stale activation target consent')
        require_fresh(session.created,consent.created)
    guard()
    hash_fn=hasher or file_hash
    for name,digest in session.backend.files:
        if hash_fn(Path(session.backend.directory)/name)!=digest:raise RestoreError('Activation tool/DLL changed; consent invalidated')
        guard()
    observe_fn=observer or observe
    fresh=observe_fn(session.target.udid,session.backend.info_path);guard()
    if fresh!=session.target:raise RestoreError('Activation target/firmware/state changed; prepare and confirm again')
    argv=[session.backend.path,'activate','--udid',fresh.udid,'--batch'];event=on_event or (lambda text:None)
    guard()
    result=runner(argv,event) if runner is not None else activation_runner(argv,event,prelaunch=guard)
    try:after=observe_fn(fresh.udid,session.backend.info_path);readback=after.public() if (after.udid,after.product,after.hardware,after.version,after.build)==(fresh.udid,fresh.product,fresh.hardware,fresh.version,fresh.build) else {'state':'UNKNOWN','error':'Readback identity mismatch'}
    except (ValueError,OSError,RuntimeError):readback={'state':'UNKNOWN','error':'Readback unavailable'}
    state=readback.get('state','UNKNOWN')
    return {'status':'ACTIVATED_REPORTED_AFTER_RETRY' if result['returncode']==0 and state=='Activated' else 'RETRY_NOT_VERIFIED','backend_returncode':result['returncode'],'readback':readback,'owner_challenge':bool(result.get('challenge')),'activation_lock':'UNKNOWN; no account-lock removal claim','notice':'Use owner on-device/official Apple setup for challenges. Exit zero alone is not activation proof.','source':APPLE_HELP}

def diagnostics_snapshot(udid):
    captured=[]
    def observer(value):
        snapshot=observe(value);captured.append(snapshot);return snapshot
    return diagnostics(udid,observer=observer),captured[0] if captured else None
