"""Offline documentary compatibility CHECKER. No exploit/download/execute path."""
from datetime import date
import re
from .downgrade import version_tuple
RETRIEVED='2026-11-08'
HARDWARE_SOURCE='https://github.com/libimobiledevice/libirecovery/blob/3301fe7d834a485b368cd7edf20f7535d6d598b4/src/libirecovery.c'
PAL='https://github.com/palera1n/palera1n/blob/3ba32c40dbd90b9bcff1a71b5f9ee26c3388b0ad/README.md'
DOPA='https://github.com/opa334/Dopamine/blob/5b1d2c1c3bf54dd8e3641d29c60cd3a0c13cde88/README.md'
CHECK='https://checkra.in/'
BUILD_SOURCE='https://gist.github.com/Siguza/0331c183c8c59e4850cd0b62fd501424'
# Conservative small stable-build subset, NOT an all-release database.
KNOWN_BUILDS={'15.0':('19A346',),'15.4.1':('19E258',),'16.0':('20A362',),'16.5.1':('20F75',),'16.6':('20G75',),'16.6.1':('20G81',),'16.7':('20H19',),'16.7.1':('20H30',),'17.0':('21A329',),'17.3.1':('21D61',),'14.5':('18E199',)}
# Exact ProductType/chip combinations from the pinned libirecovery registry.
HARDWARE={**{f'iPhone8,{n}':(9,(0x8000,0x8003)) for n in (1,2,4)},**{f'iPhone9,{n}':(10,(0x8010,)) for n in range(1,5)},**{f'iPhone10,{n}':(11,(0x8015,)) for n in range(1,7)},**{f'iPhone11,{n}':(12,(0x8020,)) for n in (2,4,6,8)},**{f'iPhone12,{n}':(13,(0x8030,)) for n in (1,3,5,8)},**{f'iPhone13,{n}':(14,(0x8101,)) for n in range(1,5)},**{f'iPhone14,{n}':(15,(0x8110,)) for n in range(2,9)}}
ENTRIES=(
 {'project':'palera1n','source':PAL,'chips':(9,10,11),'intervals':(('15.0','16.7.1'),),'hosts':('Linux','Darwin'),'mode':'dfu','limits':'Bounded iPhone subset only, not all upstream iPads/T2/tvOS. Upstream A11 has security-state/reset prerequisites; no steps are performed here. No Windows/WSL or ordinary VM support claimed.'},
 {'project':'Dopamine','source':DOPA,'chips':(9,10,11,12,13,14,15),'intervals':(('15.0','17.3.1'),),'hosts':('on-device',),'mode':'normal','limits':'On-device signed app/installation prerequisites; not a Windows native executor. Upstream additionally documents broader arm64 and A12/A13 ranges, but unknown exact builds remain UNKNOWN here.'},
 {'project':'checkra1n 0.12.4 beta','source':CHECK,'chips':(9,10,11),'intervals':(('12.0','14.5'),),'hosts':('Linux','Darwin'),'mode':'dfu','limits':'Conservative upper bound 14.5, not the site headline "12 and up" as unlimited support. Beta software, A11 security restrictions; no passcode decryption. No Windows execution.'},)

def check_compatibility(product='',chip=None,ios='',build='',host='',mode='unknown',today=None):
    current=today or date.today();stale=(current-date.fromisoformat(RETRIEVED)).days>30
    common={'retrieved':RETRIEVED,'database_status':'STALE' if stale else 'CURRENT_SNAPSHOT_PARTIAL','hardware_source':HARDWARE_SOURCE,'build_source':BUILD_SOURCE,'execution_implemented':False,'notice':'Documentation-only candidate is NOT hardware-tested, Activation Lock release, passcode decryption or instruction to run a jailbreak. Unknowns are never green support.'}
    try:version=version_tuple(ios)
    except ValueError:version=None
    hardware=HARDWARE.get(product);identity_known=bool(hardware and chip in hardware[1])
    # Exact release/build pair only. Bare versions, RC/beta suffixes and new patches unknown.
    key=ios.removesuffix('.0') if ios.count('.')==2 and ios.endswith('.0') else ios
    if identity_known and version is not None:
        family=hardware[0]
        if (family in (9,10) and version>=(16,0,0)) or (family==11 and version>=(17,0,0)) or (product in ('iPhone14,7','iPhone14,8') and version<(16,0,0)) or (product=='iPhone14,6' and version<(15,4,0)):
            identity_known=False
    build_known=bool(build and build in KNOWN_BUILDS.get(key,()))
    results=[]
    for entry in ENTRIES:
        status='UNKNOWN';reasons=[]
        if stale:reasons.append('Snapshot older than 30 days; verify primary project again')
        if not identity_known:reasons.append('Exact known ProductType/chip combination not established')
        if version is None or not build_known:reasons.append('Stable exact iOS/build pair missing, beta/RC or outside conservative build subset')
        if not stale and identity_known and version is not None and build_known:
            if hardware[0] not in entry['chips'] or not any(version_tuple(low)<=version<=version_tuple(high) for low,high in entry['intervals']):status='OUTSIDE_RECORDED_SCOPE'
            elif host not in entry['hosts']:status='HOST_WORKFLOW_UNSUPPORTED';reasons.append('Required documented host: '+', '.join(entry['hosts']))
            elif mode!=entry['mode']:status='PREREQUISITES_INCOMPLETE';reasons.append('Documented device mode prerequisite: '+entry['mode']+'; checker does not change it')
            else:status='DOCUMENTED_CANDIDATE_ONLY'
        results.append({**entry,'status':status,'reasons':reasons,'retrieved':RETRIEVED})
    return {**common,'input_provenance':'Caller-supplied fields; observed fields only when explicitly populated from device metadata','results':results}
