# OpenFoneRecover v0.7 — experimental Device Recovery

Original desktop app with seven modern dark views: read-only detection, firmware
inspection, backup-file export, and guarded optional Apple-authorized operations.
**Not universal unlocking, unsigned downgrade, or validated hardware repair.**

## New in v0.7
- Activation status: actual exposed `ActivationState` via read-only
  `ideviceinfo -u selectedUDID -s -x`; no auto-pairing. Unavailable stays unknown.
- Real normal activation retry adapter: separate target-specific Apple-data
  consent, fresh observation, reviewed TLS-validating native build, fixed batch
  invocation and status readback. No passwords/custom servers/tickets/force flags.
- **Downgrade (Erase)** uses the real targeted restore executor, never a mock
  success button. Exact observed recovery/DFU identity, matching stock IPSW,
  full-file rehash, modern reviewed backend and separate typed irreversible-loss
  confirmation remain mandatory. Apple must authorize the older firmware at
  runtime. Signing/SEP/baseband/secure boot can refuse it. No unsigned bypass.
- Offline jailbreak **compatibility checker only** with source/date, strict
  product/chip/iOS/build/host boundaries and stale/unknown states. No exploit,
  jailbreak binary, download or executor. Windows is not assumed supported.
- Carrier guidance never interprets SIM Ready as carrier-unlocked. Only your
  carrier authorizes carrier unlock; account locks and MDM remain separate.
- Fixed CLI examples, not an arbitrary terminal or shell command launcher.

**Keep My Data remains default and cannot execute:** reviewed upstream update
may fall back to erase. Downgrade mode requires explicit Erase selection; mode
selection/file inspection/preparation never starts a restore. User acceptance of
loss during development is NOT runtime consent to erase an actual phone.

## Native prerequisites and distribution

Upstream activation/TSS sources disable TLS checks; TSS also has HTTP fallbacks.
v0.7 rejects an unpatched PATH-only execution backend. A pinned official-source
Windows build recipe enables TLS/hostname verification and Windows native CA
trust, disables activation redirects, bounds requests, and removes HTTP TSS
fallbacks. No proprietary drivers or random binary bundles are redistributed.
Native build and app installer have separate CI evidence. A release is **NOT
turnkey for activation/restore unless its verified runtime report explicitly says
`native_restore_backend_bundled: true`**. Otherwise install the reviewed stack
from its successful build using documented recipe; ordinary unpatched tools do
not satisfy the execution gate. Drivers/USB/trust remain external prerequisites.
See [research and operation contract](docs/OPERATIONS-v0.7.md) and
[Windows evidence](docs/WINDOWS-v0.7.md). Missing tools yield errors, not success.

Existing read-only detection, bounded ZIP/plist inspection/streaming hash,
manual-vs-observed firmware compatibility and backup inventory/search/export
remain functional. USB enumeration never proves lock status or data access.
No backup needed for detection/inspection; no backup means erase can destroy the
only data copy. Activation Lock may remain after any restore.

## Source / CLI
Python 3.11+, optional GUI `python -m pip install ".[gui]"`;
`python -m openfonerecover gui`. Use `python -m openfonerecover --help`.
Read-only: `devices`, `activation-status --udid ...`, `carrier-guidance`,
`jailbreak-check`, `firmware-inspect FILE.ipsw`.
Separate transactions: `activation-prepare` / `activation-run`,
`restore-prepare` / `restore-run`, `downgrade-prepare` / `downgrade-run`.
Run commands require separate interactive consent; no unattended --yes.
No credentials, arbitrary shell, automatic downloads or telemetry.

Private repo: https://github.com/aamitojj/OpenFoneRecover
Windows workflow: https://github.com/aamitojj/OpenFoneRecover/actions/workflows/windows.yml
Unsigned per-user Inno installer. No driver/security-setting changes.
All development device-operation tests are mocks. No phone, real IPSW,
activation, restore or jailbreak was tested. Backend exit0 is not verified repair.

Tests: `QT_QPA_PLATFORM=offscreen python -W error::ResourceWarning -m unittest discover -s tests -v`.
MIT original app; replaceable Qt/PySide/Shiboken LGPL shared libraries, Python/
PyInstaller notices and corresponding sources/rebuild materials in payload.
Native tools GPL/LGPL sources must accompany binaries; see THIRD_PARTY_NOTICES.md.
