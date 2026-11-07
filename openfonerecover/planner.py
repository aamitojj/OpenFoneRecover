"""Local condition-specific guidance, not an unlock or device-operation engine.

Symptom and ownership context are explicit user selections. USB data never diagnoses
locks. No credentials, commands, network access or device handles enter this module.
"""
from __future__ import annotations

SOURCES = {
    'passcode': 'https://support.apple.com/en-us/118430',
    'activation': 'https://support.apple.com/en-us/108934',
    'activation_security': 'https://support.apple.com/en-us/108794',
    'carrier': 'https://support.apple.com/en-us/109316',
    'sim': 'https://support.apple.com/en-us/118228',
    'recovery': 'https://support.apple.com/en-us/118106',
    'signing': 'https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web',
}
CONDITIONS = {
    'unknown': 'Unknown / not sure which condition',
    'passcode_disabled': 'Forgotten passcode / iPhone Unavailable',
    'activation_lock': 'Activation Lock / Locked to Owner',
    'carrier_lock': 'Carrier restriction / SIM not supported',
    'sim_pin_puk': 'Locked SIM / PIN or PUK prompt',
    'mdm': 'Company or school Remote Management',
    'boot_loop': 'Boot loop / stuck on Apple logo',
    'recovery_mode': 'Connect-to-computer / recovery mode',
    'dfu_mode': 'DFU mode reported by a trusted backend',
    'no_cellular_plan': 'No active SIM / cellular plan; offline use',
    'hardware_fault': 'Hardware concern / damage / no power',
}
_OPTIONS = {'unknown', 'yes', 'no'}


def _label(value):
    if not isinstance(value, str) or len(value) > 100 or any(ord(c) < 32 for c in value):
        raise ValueError('Model/iOS label must be <=100 printable characters; do not enter secrets')
    return value


def build_plan(condition='unknown', *, owner='unknown', backup='unknown', activated='unknown',
               priority='preserve-data', model='', ios='') -> dict:
    if condition not in CONDITIONS:
        raise ValueError('Unknown condition; use an explicit listed symptom')
    if owner not in _OPTIONS or backup not in _OPTIONS or activated not in _OPTIONS:
        raise ValueError('Context must be yes, no or unknown')
    if priority not in ('preserve-data', 'restore-usability'):
        raise ValueError('Unknown priority')
    plan = {'condition': condition, 'condition_label': CONDITIONS[condition],
            'basis': 'User-described symptom, NOT a verified lock diagnosis or USB inference',
            'context': {'owner_authorized': owner, 'has_existing_backup': backup, 'already_activated': activated,
                        'priority': priority, 'model_user_reported': _label(model), 'ios_user_reported': _label(ios)},
            'status': 'conditional_manual_guidance', 'application_action': 'planner_only',
            'device_actions_executed': False, 'lock_status_verified': False,
            'data_preservation_guaranteed': False, 'data_loss_risk': 'condition_dependent',
            'before_any_change': ['Record exact visible screen, model/iOS if known and available backup sources.',
                                  'Preserve accessible existing backups; this release does not acquire protected data from a locked phone.'],
            'guidance': [], 'warnings': ['No device operation is performed by generating this plan.',
                                      'Connection, recovery/DFU mode and ProductType do not establish lock status or data access.'],
            'sources': [], 'unsupported_here': ['Lock bypass, password cracking, active erase/flash/restore and hardware repair']}
    def route(lines, refs, risk):
        plan['guidance'].extend(lines)
        plan['sources'] = [SOURCES[key] for key in refs]
        plan['data_loss_risk'] = risk
    if condition == 'unknown':
        plan['status'] = 'needs_context'
        route(['Identify the exact prompt before selecting a recovery path. Screen passcode, Activation Lock, carrier lock, SIM PIN and MDM are different states.',
               'No unlock/restore recommendation can be selected from USB enumeration alone.'], ['passcode', 'activation', 'carrier', 'sim'], 'unknown')
    elif condition == 'passcode_disabled':
        route(['Use Apple\'s current passcode recovery guidance. An eligible recent-passcode reset may apply; otherwise resetting erases the device.',
               'A reset is not recovery of the old passcode or protected original data. Existing backups and subsequent activation requirements matter.'], ['passcode', 'activation'], 'erasing_reset')
        plan['warnings'].append('ERASE RISK: the ordinary forgotten-passcode reset erases device data; Activation Lock may remain.')
    elif condition == 'activation_lock':
        route(['Use the linked owner Apple Account or supported prior-device-passcode route; recover the account if needed.',
               'Ask the previous owner to remove the device from their account, or seek eligible Apple support with proof of purchase. Managed devices go to IT.',
               'A commercial local bypass claim is not proof of permanent Apple server-side ownership removal.'], ['activation', 'activation_security'], 'route_dependent')
        plan['warnings'].append('Erasing/restoring alone does not remove Activation Lock. Account recovery/support outcomes are not guaranteed.')
    elif condition == 'carrier_lock':
        route(['Ask the current carrier to assess eligibility and authorize a network unlock.',
               'Carrier restriction is separate from SIM PIN/PUK, Activation Lock, device passcode, blacklisting and an inactive plan.'], ['carrier'], 'carrier_route_dependent')
        plan['warnings'].append('No software claim here clears a carrier blacklist, unpaid account, incompatible radio or lost/stolen designation.')
    elif condition == 'sim_pin_puk':
        route(['Do not guess the SIM PIN or PUK. Contact the SIM/eSIM issuing carrier.',
               'The carrier can advise the correct PIN/PUK or replacement SIM/eSIM where required.'], ['sim'], 'permanent_sim_lock_if_guessed')
        plan['warnings'].append('Repeated wrong PIN/PUK attempts can permanently lock the SIM/eSIM; PUK-exhausted may require replacement.')
    elif condition == 'mdm':
        route(['Contact the organization\'s administrator to review ownership, supervision and server-side enrollment/release.',
               'Skipping a setup screen or changing a local profile is not proof of release from organizational enrollment. Management may return after erase/setup.'], ['activation'], 'organization_route_dependent')
        plan['warnings'].append('Do not remove management or erase an organization-owned device without its administrator\'s authorization.')
    elif condition in ('boot_loop', 'recovery_mode', 'dfu_mode'):
        route(['Consult Apple\'s recovery guidance; where appropriate, assess Update before Restore. No operation is invoked here.',
               'Restore reinstalls iOS and erases device data. Update is intended to retain data but success/data preservation is not guaranteed.',
               'Use only a matching build eligible for Apple authorization; seek service for persistent failures or damaged controls.'], ['recovery', 'signing', 'activation_security'], 'restore_erases_update_not_guaranteed')
        plan['warnings'].append('ERASE RISK: Restore erases data, does not clear Activation Lock, and is not implemented in this release.')
        if condition == 'dfu_mode':
            plan['warnings'].append('DFU is a USB/boot mode, not a diagnosis of the lock, installed iOS or hardware fault. No DFU exit/reboot/upload command is provided.')
    elif condition == 'no_cellular_plan':
        route(['An already-activated, passcode-accessible device may use available local content/apps without a cellular plan; network services still need connectivity.',
               'If not already activated, follow Apple\'s legitimate activation/account requirements. No activation-free universal offline-use claim is made.'], ['activation_security', 'carrier'], 'no_erase_recommended')
        if activated != 'yes':
            plan['warnings'].append('Activation is not confirmed by this context. Do not assume the device can reach usable local apps offline.')
    elif condition == 'hardware_fault':
        route(['Seek an authorized or qualified repair/data-preservation assessment for physical damage, no power or persistent recovery failures.',
               'Software cannot promise to repair failed components or recover inaccessible encrypted storage. If data matters, state that priority before any proposed restore.'], ['recovery'], 'repair_or_restore_may_lose_data')
        plan['warnings'].append('Avoid treating no USB detection as proof that the phone is dead or merely software-locked.')
    if backup != 'yes' and priority == 'preserve-data' and condition in ('passcode_disabled', 'boot_loop', 'recovery_mode', 'dfu_mode', 'hardware_fault'):
        plan['before_any_change'].insert(0, 'STOP BEFORE ERASING: no usable backup is confirmed and preserving data is the priority. Seek a preservation assessment; do not promise a no-data-loss reset.')
    if owner != 'yes':
        plan['status'] = 'authorization_unconfirmed' if owner == 'unknown' else 'not_authorized'
        plan['before_any_change'].insert(0, 'No changes should be attempted without verified ownership/administrator authorization. Guidance does not grant authorization.')
    if not model or not ios:
        plan['warnings'].append('Exact model/iOS context is incomplete; no device/build-specific success or compatibility prediction is made.')
    return plan


def format_plan(plan: dict) -> str:
    lines = ['CONDITIONAL RECOVERY PLAN — GUIDANCE ONLY', plan['condition_label'],
             'Status: ' + plan['status'], plan['basis'],
             'Device actions executed: NO • Lock status verified: NO • Data preservation guaranteed: NO',
             'Data-loss risk: ' + plan['data_loss_risk']]
    for heading, key in [('BEFORE ANY CHANGE', 'before_any_change'), ('OFFICIAL / MANUAL ROUTE', 'guidance'),
                         ('WARNINGS', 'warnings'), ('NOT IMPLEMENTED HERE', 'unsupported_here'), ('SOURCES', 'sources')]:
        lines += ['', heading] + ['• ' + text for text in plan[key]]
    return '\n'.join(lines)
