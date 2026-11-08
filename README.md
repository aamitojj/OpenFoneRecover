# OpenFoneRecover v0.8.2 — simple Device Recovery

Original Home feature cards: **Detect Device**, **Install / Downgrade Firmware**,
**Activation**, **Backups**, **Compatibility**. No universal unlocking claims.

## Firmware: four clear steps
1. **Choose Firmware**: local stock .ipsw, automatically inspected/hashed in a
   background worker. No automatic download or device operation.
2. **Check Device**: actual USB/Recovery observations, actionable connection
   guidance. Select the exact target if more than one is present. PnP is not trust.
3. Explicitly choose **ERASE workflow**, then review the separate
   device/firmware-bound **Erase and proceed / Cancel** loss confirmation. Keep is inspection-only: no
   validated preserving update exists, and it never falls back to erase.
4. **Install** invokes the real signed native restore backend after all checks.
   For a normal phone exposing exact UDID/ECID/board/chip, the same confirmation
   can authorize source-reviewed automatic Recovery entry, bounded same-ECID wait,
   fresh validation and restore. Missing identity/trust/driver access means clear
   manual Recovery guidance, not invented automatic success.

Older firmware must match exact hardware and be authorized by Apple at runtime.
No unsigned/custom-firmware boot or account-lock removal. Native restore handles
normal reboot protocol; exit0 does not prove the phone booted or activated.
No physical phone/real IPSW was tested. Operation tests use injected mocks.

## v0.8.2 Recovery and confirmation fixes
- Startup, sidebar, Home and Firmware scans all query normal and Recovery modes.
  Recovery observations have separate rows; USB candidates never count as verified identity.
- Clear stale observations before each combined refresh. Preserve sanitized
  Recovery error/exit categories separately from symptom guidance.
- Display `iPhone17,2` correctly as iPhone 16 Pro Max; number selectable observations
  without printing ECID in their labels. Multiple targets require selection.
- Replace GUI phrase typing with default-Cancel **Erase and proceed** confirmation.
  Cancel, Escape, window close and Return never authorize erase. Exact device,
  firmware, backend, original expiry and single-use execution checks remain.
- Re-observe the same exact Recovery identity if normal metadata becomes unavailable;
  reject changed hardware/tool/backend and failed Recovery-entry commands.
- Retain all v0.8.1 safeguards below. CLI still uses separate typed confirmation.
See [v0.8.2 validation and limits](docs/WINDOWS-v0.8.2.md).

## Retained v0.8.1 audited bugfixes
- Original five-minute consent/session ages are rechecked after slow checks and
  immediately before each changing process starts. Normal-to-Recovery delegation
  does not renew either age. Ages must remain strictly below 300 seconds.
- Home advanced symptom/data-preference changes refresh guidance immediately.
- CLI preparation reports verified native-stack context instead of incorrectly
  claiming every tool is unbundled. Installed EXE remains GUI-only; terminal
  commands require the Python package.
No new restore/update/unlock features. Expiry never kills an already-started flash.
See [v0.8.1 validation and limits](docs/WINDOWS-v0.8.1.md).

## What's fixed / what's unknown
Recovery target selection, lost normal hardware fields, misleading always-BLOCKED
status and hidden erase workflow were confirmed v0.7 faults. v0.8 adds simpler
human summaries/optional advanced details and strict frozen-path/space/PATH/no-device
Windows smokes. No specific user-PC backend-path failure has been established.
A user reported DEVICE_INACCESSIBLE on an iPhone 16 Pro Max. Its Windows version,
Apple Devices recognition and live mode are still needed for PC-specific diagnosis.
See [audit, primary source and safety](docs/OPERATIONS-v0.8.md).

Read-only detection/firmware checks require no backup; erasing without a usable
backup may destroy the only copy. Activation status is not Activation Lock.
Activation retry remains normal Apple workflow with separate data-transfer consent.
Carrier/MDM/SIM ownership actions stay guidance. Jailbreak feature is a sourced
compatibility CHECKER ONLY. Existing unencrypted backup inventory/search/export
retains source/path protections; no encryption cracking or raw flash recovery.

## Windows and source
Genuine unsigned per-user Inno installer; compatible Apple Devices/iTunes/USB
service/driver/trust prerequisites remain external. No automatic driver changes
or security weakening. Reviewed native tools use ofr-tls-apple-2, verified hashes,
TLS/hostname/Windows CA checks and no HTTP TSS fallback. Matching complete native
source ZIP accompanies each native binary release. Verify the actual release's
runtime/CI evidence, not just a recipe or mock tests.

Private repo: [OpenFoneRecover](https://github.com/aamitojj/OpenFoneRecover)
Python3.11+: `python -m pip install ".[gui]"`; `python -m openfonerecover gui`.
CLI fixed commands remain available via `python -m openfonerecover --help`.
GUI v0.8 additionally supports the guarded normal-to-Recovery transaction.
Tests: `QT_QPA_PLATFORM=offscreen python -W error::ResourceWarning -m unittest discover -s tests -v`.
[Windows validation](docs/WINDOWS-v0.8.md); [licences](THIRD_PARTY_NOTICES.md).
Original app MIT. Replaceable Qt/LGPL libraries and full corresponding native
sources/notices/build instructions supplied; no proprietary Apple drivers.
