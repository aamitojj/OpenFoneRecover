# OpenFoneRecover v0.6 — experimental Device Recovery

Windows desktop utility with one-click **read-only detection**, local firmware
inspection/preflight, backup-file export, and a NEW **real optional signed ERASE
restore executor**. Not a universal unlocker; not a guarantee of repair.

**Important:** the installer does NOT bundle modern native restore tools. Current
trusted upstream `idevicerestore` + `irecovery`, compatible USB drivers, an exact
observed recovery/DFU iPhone and matching stock IPSW are prerequisites. Without
these the operation is refused with a specific error, not simulated success.
See [complete prerequisites and safeguards](docs/RESTORE-v0.6.md).

## What works

- Modern PySide6 dark UI with tactile raised buttons and six functional views.
- No Backup Recovery: asynchronous read-only normal/recovery scan, conditional
  guidance and firmware navigation. No backup required to detect/inspect.
- Device details only when exposed by installed read-only tools; Windows PnP
  fallback stays generic. USB presence is not trust, data access or a lock diagnosis.
- Bounded local IPSW ZIP/plist inspection and streaming SHA256, exact
  ProductType/board/chip/variant preflight, manual-vs-observed identity separation.
- Separate experimental ERASE preparation, typed target/build/hash-specific
  irreversible-loss consent, full rehash/tool fingerprint/fresh ECID-targeted
  observation before a real backend process. No active timeout/automatic kill.
- Exit 0 means backend completion only, NOT verified repair or activation.
- Completed unencrypted Manifest.db backup inventory/search/selected-file export
  to a new directory, read-only source and path protections retained.

**Keep My Data remains the safe default preference, but update execution is
still disabled.** There is no automatic fallback to erase. Erase selection alone
never runs anything. No usable backup means erasing can destroy the only data copy.
Activation Lock can remain after restore. No hardware, real IPSW or phone restore
was tested in development; all operation tests inject mock runners.

## Source / CLI

Python 3.11+; standard-library core. Optional GUI:
`python -m pip install ".[gui]"` then `python -m openfonerecover gui`.

Read-only: `devices`, `recovery-info`, `firmware-inspect FILE.ipsw`,
`recovery-prepare FILE.ipsw`, `restore-prepare FILE.ipsw --ecid 0x...`.
Experimental `restore-run FILE.ipsw --ecid 0x...` requires an interactive terminal
and a separate explicit typed acknowledgement; no unattended --yes. The GUI
provides the same separated prepare/confirmation/run transaction.

`inspect BACKUP`, `list BACKUP --search note`, `export BACKUP --id FILEID
--output NEW_DIRECTORY` retain original source protections. No encryption cracking,
iCloud acquisition, raw flash undelete, semantic contacts/messages previews or new
backup acquisition. No passcode/Activation Lock/MDM/carrier bypass or exploits.

## Distribution / validation

PRIVATE repository: https://github.com/aamitojj/OpenFoneRecover
Windows builds: https://github.com/aamitojj/OpenFoneRecover/actions/workflows/windows.yml
Genuine unsigned per-user Inno installer; no admin/driver/security-setting changes.
Version-specific CI and actual asset evidence, not a source-code claim, establishes
Windows install/runtime/uninstall validation. No physical-iPhone validation.
Historical v0.2 Wine failure is not Windows validation and not used as current proof.
See [v0.6 Windows details](docs/WINDOWS-v0.6.md),
[capabilities](docs/CAPABILITIES.md), [validation](docs/VALIDATION-v0.6.md),
[upstream/Apple evidence and safety](docs/RESTORE-v0.6.md),
[competitor claims comparison](docs/COMPETITOR-RESEARCH.md).

Run tests: `QT_QPA_PLATFORM=offscreen python -W error::ResourceWarning -m unittest discover -s tests -v`.
Original app MIT, no warranty. Qt/PySide/Shiboken LGPLv3 shared libraries remain
replaceable; Python/PyInstaller/third-party notices and exact corresponding Qt
sources/rebuild source are included in Windows payload. See THIRD_PARTY_NOTICES.md
and docs/SOURCE-ACCESS.md. Optional external native tools are not redistributed.
No telemetry or app-network APIs; the explicitly executed native restore backend
performs normal Apple network authorization. No passwords/credentials collected.
