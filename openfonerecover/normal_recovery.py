"""Consented normal -> Recovery -> ordinary signed ERASE transaction. Never run in tests."""
from dataclasses import dataclass,field,replace
from pathlib import Path
import hashlib,subprocess,time,uuid
from threading import Lock
from .activation import observe,probe_activation
from .firmware import DeviceIdentity,prepare_recovery,validate_prepared
from .restore import (RestoreError,probe_backend,prepare_erase,execute_erase,consent_for,
    confirmation_text,file_hash,observe_target,validate_payload_paths,_target_tuple,canonical_ecid,require_fresh,Consent,binding as erase_binding)
from .downgrade import assess_downgrade
SOURCE='https://github.com/libimobiledevice/libimobiledevice/blob/fa0f79190142bc309307967c058f89c1b36eb6b8/tools/ideviceenterrecovery.c'
@dataclass
class NormalSession:
    plan:object
    observation:object
    backend:object
    entry_path:str
    entry_hash:str
    intent:str='erase-restore'
    version_context:tuple=()
    created:float=field(default_factory=time.monotonic)
    session_id:str=field(default_factory=lambda:uuid.uuid4().hex)
    consumed:bool=False
    lock:object=field(default_factory=Lock,repr=False)
def binding(session):
    return hashlib.sha256(repr((session.plan,session.observation,session.backend,session.entry_path,session.entry_hash,session.intent,session.version_context,session.session_id)).encode()).hexdigest()
def normal_phrase(session):
    p=session.plan
    return 'ENTER RECOVERY AND ERASE '+p.target.product_type+' ECID '+canonical_ecid(p.target.identifier)+' BUILD '+p.firmware.build_version+' SHA256 '+p.firmware.sha256+' INTENT '+session.intent+' I ACCEPT IRREVERSIBLE DATA LOSS WITHOUT A BACKUP; TRUST SESSION MAY BE REQUESTED; ACTIVATION LOCK MAY REMAIN'
def normal_consent(session,text):
    if session.consumed or text!=normal_phrase(session):raise RestoreError('Exact separate entry-and-erase consent required; prepare again')
    require_fresh(session.created,session.created)
    return (session.session_id,binding(session),time.monotonic())
def normal_gui_consent(session,prepared_binding,accepted=False):
    if accepted is not True or session.consumed or binding(session)!=prepared_binding:
        raise RestoreError('GUI entry/erase confirmation missing or preparation changed; check device again')
    require_fresh(session.created,session.created)
    return (session.session_id,prepared_binding,time.monotonic())

def normal_identity(observation):
    if observation.ecid is None or observation.chip_id is None or observation.board_id is None:raise RestoreError('Normal mode did not expose exact ECID/chip/board. Use official manual Recovery, then Check Device; no IDs guessed')
    return DeviceIdentity(observation.product,observation.hardware,observation.chip_id,observation.board_id,observation.version,'observed-libimobiledevice',hex(observation.ecid),'ECID')
def prepare_normal(plan,udid,intent='erase-restore',cancel=None,*,observer=None,probe=None,recovery_observer=None):
    if plan.preference!='erase':raise RestoreError('Choose the ERASE workflow explicitly; Keep never switches automatically')
    if intent not in ('erase-restore','downgrade-erase'):raise RestoreError('Unsupported operation intent')
    backend=(probe or probe_backend)();directory=Path(backend.native_directory)
    files=dict(backend.native_files);entry=directory/'ideviceenterrecovery.exe'
    if entry.name not in files or file_hash(entry)!=files[entry.name]:raise RestoreError('Verified bundled ideviceenterrecovery missing/changed')
    try:actual=(observer or observe)(udid,str(directory/'ideviceinfo.exe'))
    except RestoreError as normal_error:
        recovered=_fresh_recovery(plan.target,backend,recovery_observer,'Preparation: normal metadata inaccessible')
        recovery_plan=prepare_recovery(plan.firmware,recovered,'erase',plan.backup)
        session=prepare_erase(recovery_plan,cancel,probe=lambda:backend,observer=recovery_observer)
        session.intent=intent
        if intent=='downgrade-erase':session.version_context=tuple(sorted((str(k),str(v)) for k,v in assess_downgrade(plan.firmware.product_version).items()))
        return session
    target=normal_identity(actual)
    if _target_tuple(target)!=_target_tuple(plan.target):raise RestoreError('Normal target changed; prepare again')
    checked=prepare_recovery(plan.firmware,target,'erase',plan.backup)
    if checked.compatibility!='LOCAL_METADATA_MATCH_ONLY' or checked.identity_index is None:raise RestoreError('Exact firmware compatibility not established')
    candidates=[i for i in checked.firmware.identities if i.device_class.lower()==target.hardware_model.lower() and i.variant=='Customer Erase Install (IPSW)']
    if len(candidates)!=1 or candidates[0].index!=checked.identity_index:raise RestoreError('Ambiguous backend identity; no Recovery entry permitted')
    if not target.product_type.startswith('iPhone') or target.chip_id<0x7000:raise RestoreError('Experimental operation scope requires supported exact iPhone identity')
    validate_payload_paths(checked.firmware)
    context=()
    if intent=='downgrade-erase':
        assessment=assess_downgrade(checked.firmware.product_version,actual.version,'observed-bound')
        if assessment['direction']!='OLDER_SELECTED':raise RestoreError('Selected firmware is not older than actual normal-mode iOS; use Install/reinstall')
        context=tuple(sorted((str(k),str(v)) for k,v in assessment.items()))
    return NormalSession(checked,actual,backend,str(entry),files[entry.name],intent,context)
def enter_runner(argv,*,prelaunch):
    # This is STATE CHANGING, only reached after the separate entry+erase consent.
    # Timeout is allowed for this pre-flash transition command; never for a flasher.
    try:
        prelaunch()
        result=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,shell=False,timeout=25,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    except (OSError,subprocess.TimeoutExpired):raise RestoreError('Recovery entry failed/timed out. Check the phone for Trust prompt; use official manual Recovery. No restore started') from None
    if result.returncode:raise RestoreError('Recovery entry refused. Unlock/respond to the phone yourself or use official manual Recovery. No restore started')
def _fresh_recovery(expected,backend,observer,stage):
    try:actual,mode=(observer or observe_target)(expected.identifier,backend)
    except (ValueError,OSError):
        raise RestoreError(stage+': selected Recovery interface also unavailable. Refresh Check Device; check whether Apple Devices sees Recovery. Compatible Apple SetupAPI access is required; no restore started.') from None
    if _target_tuple(actual)!=_target_tuple(expected) or mode!='recovery':
        raise RestoreError(stage+': different target/hardware/mode observed; no restore started')
    return actual

def execute_normal(session,consent,cancel=None,on_event=None,*,observer=None,recovery_observer=None,entry_runner=None,erase_runner=None,prepare=None,execute=None,clock=None,wait=None,timeout=90):
    now=clock or time.monotonic;pause=wait or time.sleep;emit=on_event or (lambda text:None)
    with session.lock:
        if session.consumed:raise RestoreError('Session consumed; prepare and confirm again')
        session.consumed=True
    def guard():
        if not consent or consent[:2]!=(session.session_id,binding(session)):raise RestoreError('Missing/expired/changed entry+erase consent')
        require_fresh(session.created,consent[2])
    guard()
    validate_prepared(session.plan,cancel);guard()
    validate_payload_paths(session.plan.firmware);guard()
    for name,digest in session.backend.native_files:
        if file_hash(Path(session.backend.native_directory)/name)!=digest:raise RestoreError('Native tool/DLL changed; consent invalid')
        guard()
    actual=None;entry_state='ALREADY_IN_RECOVERY_VERIFIED'
    try:fresh=(observer or observe)(session.observation.udid,str(Path(session.backend.native_directory)/'ideviceinfo.exe'))
    except RestoreError:
        guard()
        actual=_fresh_recovery(session.plan.target,session.backend,recovery_observer,'Before restore: normal metadata inaccessible')
        guard()
        emit('Same confirmed target is already in Recovery; no Recovery-entry command needed.')
    else:
        guard()
        if fresh!=session.observation:raise RestoreError('Fresh normal identity/state changed; prepare again')
        if cancel and cancel.is_set():raise RestoreError('Cancelled before Recovery entry')
        emit('Entering Recovery for the confirmed target. Respond to any Trust prompt on the phone; no credentials collected.');guard()
        argv=[session.entry_path,fresh.udid]
        try:
            if entry_runner is not None:entry_runner(argv)
            else:enter_runner(argv,prelaunch=guard)
        except RestoreError:
            guard()
            raise RestoreError('Recovery entry failed; refresh Check Device to observe current mode before preparing again. No restore started.') from None
        else:entry_state='CONFIRMED_TARGET_TRANSITION'
        guard()
    deadline=now()+min(max(timeout,1),120)
    while actual is None and now()<deadline:
        if cancel and cancel.is_set():raise RestoreError('Stopped waiting before flash. Phone may remain in Recovery; use manual guidance')
        try:observed,mode=(recovery_observer or observe_target)(session.plan.target.identifier,session.backend)
        except (ValueError,OSError):guard();pause(.5);continue
        guard()
        if _target_tuple(observed)!=_target_tuple(session.plan.target) or mode!='recovery':raise RestoreError('Unexpected device/identity/mode after entry; NO restore started')
        actual=observed
    if actual is None:raise RestoreError('Same-ECID Recovery was not observed in time. Check compatible Apple SetupAPI access/manual Recovery; NO restore started')
    guard()
    # Only the explicitly expected mode/source transition is allowed. All target
    # hardware/ECID/firmware remains bound; prepare_erase independently revalidates.
    plan=prepare_recovery(session.plan.firmware,actual,'erase',session.plan.backup);guard()
    inner=(prepare or prepare_erase)(plan,cancel);guard()
    if inner.backend!=session.backend:raise RestoreError('Native backend changed during Recovery transition; prepare and confirm again. No restore started')
    inner.intent=session.intent;inner.version_context=session.version_context
    # Delegate the ORIGINAL authorization ages, never renew consent during the
    # expected mode transition. Inner final launch guards enforce this too.
    inner.created=session.created
    delegated=Consent(inner.session_id,erase_binding(inner),consent[2])
    guard()
    result=(execute or execute_erase)(inner,delegated,cancel,on_event,runner=erase_runner)
    result['recovery_entry']=entry_state;result['boot_state']='UNKNOWN; backend exit is not proof of normal boot/activation'
    return result
