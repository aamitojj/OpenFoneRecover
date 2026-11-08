# v0.8 audited workflow and primary evidence
Retrieval: 8 November 2026. No physical phone or real IPSW was available. User PC
failure cause is UNKNOWN; mock tests and Windows packaging do not prove its repair.

## Confirmed v0.7 faults reproduced / fixed
1. Recovery query appended an observed target but left the manual/unknown combo
   selected. With one observation v0.8 selects it; several targets require choice.
2. Normal discovery threw away actually exposed ECID/chip/board when constructing
   firmware targets, so a normal phone could not reach an execution path. Exact
   available fields are retained with provenance; missing fields never guessed.
3. Firmware UI always printed execution BLOCKED even after compatible metadata,
   and default Keep hid the only supported erase path. New visible erase-only
   wizard separates local validation, prerequisites, consent and actual execution;
   preserving updates remain unavailable, never silently converted to erase.
4. Installed-backend smoke previously tested only version/help from repository
   cwd. v0.8 also runs actual read-only no-device queries from external paths with
   spaces, installed path with spaces and PATH stripped of system native tools.
   No specific v0.7 bundled-path failure was reproduced; user's exact PC error is
   still needed. Damaged bundles no longer silently choose PATH tools.
5. No-target UI offered technical dumps instead of actionable connection steps.
   New human summaries separate USB/PnP candidate, metadata access and Recovery;
   official cable/Apple Devices/service/trust guidance is conditional, not a guessed
   diagnosis. Technical details stay optional.

## Normal mode -> Recovery -> signed erase
Exact source (same pinned libimobiledevice as v0.7):
https://github.com/libimobiledevice/libimobiledevice/blob/fa0f79190142bc309307967c058f89c1b36eb6b8/tools/ideviceenterrecovery.c
CLI accepts POSITIONAL UDID, not a guessed --udid flag. --help/--version return
before idevice_new/lockdownd; only those probes are used in native CI. The actual
UDID invocation CHANGES MODE, and is never run in development. Source first uses
simple lockdownd then may retry a handshake if session inactive. Runtime consent
explicitly includes entry, erase, data loss, potential trust/session request and
remaining Activation Lock. User handles any trust prompt on the phone; no
password is collected. Status queries keep -s to avoid auto-pairing.

New normal_recovery.py binds exact freshly observed UDID+ECID+product+hardware+
chip+board, firmware/build/full SHA256 and operation into single-use five-minute
consent. Unknown board/chip/ECID means manual Recovery, not a fabricated normal
path. Separate confirmation happens BEFORE entry; erase checkbox alone never
executes. Rehash metadata/payload paths and all native tools/DLLs before entry.
Entry command alone has bounded25s timeout. Wait up to90s for same-ECID Recovery
using targeted read-only query; any hardware/ECID/unexpected-mode change refuses
restore. File edits/tamper still invalidate. Only expected source/mode transition
is permitted; ordinary prepare_erase/execute_erase perform independent final
checks and normal Apple authorization. Internally bound erase consent represents
the same already typed entry+erase operation, not an unattended new authorization.
Timeout/entry failure may leave phone in Recovery; report this and official manual
instructions. Never automatically kill an active flasher on timeout/close.
No extra reboot/upload/arbitrary recovery-shell command is implemented.

Original restore source:
https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/idevicerestore.c
https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/restore.c
Native restore protocol includes reboot handling (REBOOT_DEVICE/restored_reboot).
Backend exit0 is NOT observed normal boot, usability or activation. These remain
UNKNOWN without actual readback; no physical success is asserted here.

## Official connection and firmware boundaries
https://support.apple.com/en-us/108643 (computer doesn't recognize device)
https://support.apple.com/en-us/109054 (Apple Mobile Device Service)
https://support.apple.com/en-us/118106 (manual Recovery/update/restore)
https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web
Apple Devices/iTunes and compatible USB stack remain external prerequisites.
Read-only service/USB failure does not prove a lock state. No driver replacement,
service restart, trust click, protection weakening or download is automatic.
Apple signing/SEP/baseband/secure boot can reject older firmware. Local manifest
and SHA256 are NOT authenticity/signing evidence. No unsigned/custom firmware,
SHSH/nonce exploit, account/MDM/carrier bypass or jailbreak executor.

## Native distribution
Same eight upstream pins and ofr-tls-apple-2 security patches as v0.7; sixth tool
ideviceenterrecovery built from already pinned libimobiledevice. Source-reviewed
TLS peer/hostname verification ON, Windows native CA, activation redirects OFF,
plaintext TSS fallbacks removed. Every native EXE/DLL fingerprint and PE/import
closure checked. Corresponding sources: eight original pinned archives, modified
C files/recipes, runtime licences and complete official MSYS2 source archives.
Native LGPL/GPL program/library licences remain unchanged. All matching source
must accompany binaries with equivalent access. No proprietary Apple driver is
redistributed. See OPERATIONS-v0.7.md for exact remaining pins/licences/checker
scope; jailbreak compatibility is still documentary only.
