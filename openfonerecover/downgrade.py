"""Explicit erase-based downgrade intent; only normal Apple-authorized stock restore."""
import re,time
from .restore import prepare_erase,RestoreError

def version_tuple(text):
    if not isinstance(text,str) or not re.fullmatch(r'[0-9]{1,2}\.[0-9]{1,2}(?:\.[0-9]{1,2})?',text):raise RestoreError('Stable numeric iOS version required; beta/RC/ambiguous strings refused')
    return tuple(map(int,text.split('.')))+(0,)*(3-len(text.split('.')))
def assess_downgrade(selected_version,current_version='',current_source='unknown'):
    selected=version_tuple(selected_version)
    if current_source not in ('unknown','user-entered','observed-bound'):raise RestoreError('Unknown current-version provenance')
    if not current_version:return {'direction':'UNKNOWN_CURRENT_VERSION','current_version':'UNKNOWN','current_source':'unknown','signing':'UNKNOWN; runtime Apple authorization pending','route':'Generic signed ERASE restore; actual downgrade not established'}
    current=version_tuple(current_version)
    direction='OLDER_SELECTED' if selected<current else 'SAME_VERSION' if selected==current else 'NEWER_SELECTED'
    return {'direction':direction,'current_version':current_version,'current_source':current_source,'signing':'UNKNOWN; runtime Apple authorization pending','route':'Erase/restore; data loss accepted only by later separate typed confirmation','verified_downgrade':direction=='OLDER_SELECTED' and current_source=='observed-bound'}
def prepare_downgrade(plan,current_version='',current_source='unknown',cancel=None,*,evidence=None,**kwargs):
    if plan.preference!='erase':raise RestoreError('Downgrade requires explicit Erase preference; never changes Keep automatically')
    if current_source=='observed-bound' and evidence is None:raise RestoreError('Observed current version requires linked normal-mode evidence')
    if evidence is not None:
        from .restore import canonical_ecid
        linked=(evidence.ecid is not None and time.monotonic()-evidence.observed_at<=300 and canonical_ecid(hex(evidence.ecid))==canonical_ecid(plan.target.identifier) and evidence.product==plan.target.product_type and evidence.hardware.lower()==plan.target.hardware_model.lower() and evidence.version==current_version)
        current_source='observed-bound' if linked else ('user-entered' if current_version else 'unknown')
    assessment=assess_downgrade(plan.firmware.product_version,current_version,current_source)
    if assessment['direction'] in ('SAME_VERSION','NEWER_SELECTED'):raise RestoreError('Selected firmware is not older than the supplied current version; use normal signed ERASE restore instead')
    session=prepare_erase(plan,cancel,**kwargs)
    session.intent='downgrade-erase';session.version_context=tuple(sorted((str(k),str(v)) for k,v in assessment.items()))
    return session
