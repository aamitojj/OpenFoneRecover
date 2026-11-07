"""One-click read-only discovery; a backup is not required and is never acquired."""
from .devices import discover
from .recovery_info import query_recovery

def scan_no_backup(cancel=None):
    devices=discover(cancel)
    recovery=query_recovery(cancel) if not (cancel and cancel.is_set()) else {'status':'cancelled','observation':None}
    return {'normal_usb':devices,'recovery_query':recovery,'backup_required':False,
        'device_changes_performed':False,'lock_status':'UNKNOWN',
        'notice':'No backup required for detection/preflight. Protected data is not thereby accessible. Normal/USB rows and the single recovery query are separate observations, NOT associated targets.'}
