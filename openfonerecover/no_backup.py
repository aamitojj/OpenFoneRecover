"""One-click read-only discovery; a backup is not required and is never acquired."""
from .devices import discover
from .recovery_info import query_recovery
from .backup import OperationCancelled

def _check_cancel(cancel):
    if cancel and cancel.is_set():raise OperationCancelled("Device scan cancelled; partial observations discarded. Refresh to obtain current targets.")

def scan_no_backup(cancel=None):
    _check_cancel(cancel)
    devices=discover(cancel);_check_cancel(cancel)
    recovery=query_recovery(cancel);_check_cancel(cancel)
    return {'normal_usb':devices,'recovery_query':recovery,'backup_required':False,
        'device_changes_performed':False,'lock_status':'UNKNOWN',
        'notice':'No backup required for detection/preflight. Protected data is not thereby accessible. Normal/USB rows and the single recovery query are separate observations, NOT associated targets.'}


def scan_summary(result):
    normal=result['normal_usb'];recovery=result['recovery_query'];rows=normal.get('devices',[])
    identities=sum(row.get('backend')=='libimobiledevice' for row in rows)
    candidates=sum(row.get('backend')=='Windows PnP' for row in rows)
    observation=recovery.get('observation')
    if observation:
        from .device_details import friendly_model
        headline='Observed '+observation.get('mode','unknown')+' device: '+friendly_model(observation.get('product_type',''))
    else:headline='No verified Recovery identity — '+recovery.get('category',recovery.get('status','unknown'))
    return headline+'\nNormal interfaces: '+str(identities)+'; Windows USB candidates: '+str(candidates)+' (not a phone count). Normal: '+normal.get('status','unknown')+'; Recovery: '+recovery.get('status','unknown')+'; lock status unknown. Detection needs no backup and changes no device state.'

def scan_details(result):
    normal=result['normal_usb'];recovery=result['recovery_query']
    return scan_summary(result)+'\n\n'+normal.get('detail','')+'\n\nRecovery category: '+recovery.get('category',recovery.get('status','unknown'))+'\nExit code: '+str(recovery.get('returncode','unavailable'))+'\n'+recovery.get('detail','')+'\nWindows recovery backend: native SetupAPI / compatible Apple Recovery interface; NOT a libusb/WinUSB driver replacement workflow.'

def scan_rows(result):
    rows=[dict(row) for row in result['normal_usb'].get('devices',[])]
    observation=result['recovery_query'].get('observation')
    if observation:
        from .device_details import friendly_model
        rows.append({'backend':'libirecovery','label':friendly_model(observation.get('product_type','')),
          'product_type':observation.get('product_type',''),'hardware_model':observation.get('hardware_model',''),
          'identifier':'[private Recovery identity retained in memory]','identifier_kind':'ECID (withheld in table)',
          'usb_status':observation.get('mode','unknown'),'identity_status':'Recovery observation; not normal pairing',
          'detail':'Actual read-only Recovery metadata. Installed iOS, lock/trust and usability unknown.'})
    return rows
