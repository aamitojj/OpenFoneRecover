# v0.5 — No Backup Recovery and Windows build

New prominent no-backup read-only scan, minimized/provenance-labelled extended
device metadata and modern tactile raised-button UI. No backup is required for
detection or local firmware preflight; no protected data/lock/repair guarantee.
Actual restore/erase execution remains blocked. A genuine unsigned per-user
Windows installer was built and install/runtime/uninstall-smoked on a real
Windows Server 2022 runner. This is NOT physical-iPhone or Windows 10/11 hardware
validation. Successful run: https://github.com/aamitojj/OpenFoneRecover/actions/runs/42374247851
Repository: https://github.com/aamitojj/OpenFoneRecover (PRIVATE).
Windows builds: https://github.com/aamitojj/OpenFoneRecover/actions/workflows/windows.yml
See docs/WINDOWS-v0.5.md for installer/licence/testing details. Earlier version
sections below are historical. See docs/VALIDATION-v0.5.md for exact evidence.

# OpenFoneRecover v0.4 — Device Recovery (source only)

**Working local firmware inspection/preflight, not firmware flashing or lock removal.**
Select Keep My Data (default, not a guarantee) or Erase Device (NOT consent).
No firmware can simply work on every phone: exact device/board compatibility and
Apple authorization are separate prerequisites. Signing and authenticity remain
UNKNOWN from local metadata alone; Activation Lock may remain after erase.

New: `firmware-inspect FILE.ipsw`, `recovery-prepare FILE.ipsw --preference keep`,
and GUI **Device Recovery**. Read-only bounded ZIP/XML/binary plist inspection,
streaming cancellable SHA256, immutable local preflight and rehash checks work.
`recovery-execute` is explicitly disabled and errors—no device-changing command.
See [upgrade](docs/UPGRADE-v0.4.md), [primary research](docs/FIRMWARE-RESEARCH.md),
[safety contract](docs/FIRMWARE-SAFETY.md), [validation](docs/VALIDATION-v0.4.md).
Previous release archives preserved; no new Windows binary bundle/installer.

# Earlier feature overview (updated source version 0.4) — source-only researched utility update

Owner-authorized, read-only iOS backup utilities and connected-device discovery.
**Not a universal unlocker. No passcode, Activation Lock, carrier or MDM bypass.**
Independent; not affiliated with Apple, Qt or FoneLab.

## Retained discovery / guidance improvements

- Condition-specific guidance planner in CLI and GUI: explicit visible symptom/ownership/backup/activation context; official-source guidance, erase warnings and preservation-first gates. No device action or lock inference.
- Explicit optional read-only recovery/DFU query through installed `irecovery -q`, with bounded parser, hardware/ECID provenance and unknown-lock reporting. No mode changes, uploads, shell or restore.
- Competitor comparison: [documented claims vs evidence](docs/COMPETITOR-RESEARCH.md). Real device-specific tools exist; compatibility and permanence must be checked per feature, not inferred from advertising.
- [Source-only upgrade instructions](docs/UPGRADE-v0.4.md). No new Windows binary bundle or patched installer is supplied.

## Historical v0.2 Windows delivery — important status

A historical v0.2 self-contained Windows x64 **portable ZIP** was produced, with official CPython
3.14.10 and a minimal Qt/PySide/Shiboken 6.10.3 Widgets runtime. Extract fully and
run `launch.cmd`. No separate Python installation is needed. A compatible Microsoft
Visual C++ x64 runtime and supported Windows system DLLs are prerequisites.

**An OpenFoneRecover setup EXE was NOT produced.** A real, per-user NSIS installer
build kit is provided, but the absent compiler could not be installed because normal
Debian package downloads returned HTTP 500 through this environment's network proxy.
No security/signature checks were disabled or failed route circumvented. There is no
renamed Linux binary or fake installer. See [Windows instructions](docs/WINDOWS.md).

The GUI runs and is tested **offscreen on Linux**, not on actual Windows. All 43
native Windows payload files passed AMD64 PE checks, but a bounded existing-Wine smoke
could run Python/SQLite only: QtCore failed to load a DLL. Wine is not Windows and
that failure was not treated as validation success. Treat the Windows ZIP as an
**unvalidated preview**, pending a clean Windows launch/install/uninstall/device test.
No actual iPhone or real user backup was provided.

## What works now

### Desktop

- Five views: Devices, Backups, Recovery Guidance, Device Recovery, and Capabilities/official owner-recovery.
- Refresh and backend calls run in a worker thread, not the UI thread.
- Background backup validation/inventory and selected file export; immediate literal
  inventory filtering via a Qt model; multi-row selection; clear source and errors.
- Cooperative cancellation between files/chunks; closing waits safely for active IO.
  No forced thread termination. Cancellation/errors can leave partial new output.
- No active buttons for unimplemented repair/unlocking; no fake/demo devices.

### Devices

- Windows built-in PowerShell PnP fallback lists present Apple USB interfaces without
  extra Python packages. All candidates stay “Apple USB device (model unavailable)”.
  This might be iPhone, iPad, iPod or other Apple hardware; interfaces may duplicate.
- Optional installed `idevice_id -l` plus `ideviceinfo -u ID -s -x` reports actual
  ProductType, ProductVersion and DeviceName when returned. `-s` avoids auto-pairing.
- Distinguishes native-tool missing/error, PnP query failure, PnP driver/device issue,
  no visible device and unavailable detailed identity. Never infers trust/data access.
- No native USB binary or proprietary Apple driver is bundled. A raw ProductType
  identifier is not a marketing model name or a guarantee of feature compatibility.

### Backups

- Inspect completed, unencrypted iTunes/Finder-style backups (`Manifest.plist`,
  SQLite `Manifest.db` / `Files` table), search/filter metadata, resolve flat/sharded
  hashed regular payloads and export selected files.
- NEW separate output directory only; `<fileID>.bin` filenames and JSON original-path
  mapping, byte counts and SHA-256. No device restore or raw deleted-data recovery.
- Read-only SQLite, source/output separation, no overwrite; strict path validation,
  symlink/junction refusal, encryption/corruption/SQLite-sidecar rejection.
- Bundled runtime refuses exports inside its own installation tree.
- Deterministic clearly synthetic fixture generator; no personal backup in releases.

**Not implemented:** encrypted supplied-password integration, semantic contacts/messages/
media category parsers, new backup acquisition, iCloud, substantive live diagnostics,
firmware repair/erase/flash. Modern encryption and owner locks impose real limits.

## Run from source — Python 3.11+

Core CLI is standard-library only:

```sh
python -m openfonerecover --help
python -m openfonerecover capabilities
python -m openfonerecover devices
python -m openfonerecover plan --condition passcode_disabled --owner yes --backup no
# Explicit OPTIONAL query, requires installed trusted libirecovery:
# python -m openfonerecover recovery-info
python -m openfonerecover fixture ./synthetic-backup
python -m openfonerecover inspect ./synthetic-backup
python -m openfonerecover list ./synthetic-backup --search note
python -m openfonerecover export ./synthetic-backup --id 62972a93368430f0467f6d8cdd5e2f6ac2c443f5 --output ./new-export
```

The example ID matches only the synthetic fixture. Use actual IDs printed by `list`
for another backup; repeat `--id` for multiple files. Choose the directory containing
Manifest.db, not its parent Backup directory. Output parent must already exist.

Optional desktop/installable console command:

```sh
python -m venv .venv
# macOS/Linux: . .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install ".[gui]"
openfonerecover gui
# or: python -m openfonerecover.desktop
```

GUI extra pins PySide6-Essentials/Shiboken 6.10.3, not the larger Addons package.
Core declares Python 3.11+; tested source interpreter is Linux CPython 3.13.5.
Bundled Windows CPython is 3.14.10, whose CLI/SQLite were exercised under Wine only.

## Source tree

```
openfonerecover/
  backup.py       # validated read-only inventory and cancellable safe export
  devices.py      # optional native identity + built-in Windows PnP fallback
  gui.py          # threaded Devices/Backups/Capabilities interface
  desktop.py      # windowed startup with visible errors
  planner.py      # local conditional official/manual guidance, no device operation
  recovery_info.py # explicit installed irecovery -q adapter and bounded parser
  firmware.py      # bounded local IPSW inspection/hash and frozen preflight
  firmware_gui.py  # asynchronous Device Recovery view and input invalidation
  firmware_fixture.py # deterministic SYNTHETIC metadata, not firmware
  cli.py, fixture.py, capabilities.py, diagnostics.py, repair.py
packaging/
  build_windows.py, windows.nsi, windows-lock.json, source-lock.json
tests/
  test_backup.py, test_devices.py, test_gui.py, test_v02_safety.py
  test_recovery_planner.py, test_firmware.py
docs/
  WINDOWS.md, SOURCE-ACCESS.md, RESEARCH.md, CAPABILITIES.md
  COMPETITOR-RESEARCH.md, UPGRADE-v0.4.md, VALIDATION-v0.4.md
  FIRMWARE-RESEARCH.md, FIRMWARE-SAFETY.md
  ARCHITECTURE.md, ROADMAP.md, CHANGELOG.md
pyproject.toml, LICENSE, THIRD_PARTY_NOTICES.md, MANIFEST.in
```

Previous v0.1 source archive is preserved locally under releases/v0.1 and separately
at its original delivery path. Generated downloads, environments, binary stages,
caches and prior release archives are excluded from the new source ZIP. v0.2 source is also preserved locally under releases/v0.2.

## Safety / privacy / test limits

Use a private, **completed quiescent copy** of a backup. Read-only immutable SQLite
is not safe against concurrent source modification. Path checks are not an OS sandbox
against a hostile process swapping filesystem components. Reading may update access
times: this is not a forensic write blocker. Conservative metadata rules can reject
unusual legitimate filenames. Large inventories still load into RAM; worker threads
prevent IO blocking but large model/filter updates need further pagination work.

No source repair/deletion, telemetry, runtime web API, password collection or credential
storage. Native subprocesses are argument arrays with timeouts; PnP script is a fixed
read-only constant. A detected interface does not imply an iPhone is accessible or
owner-authorized. File paths, device IDs and receipts can contain personal data: do
not publish them casually. Do not execute exported untrusted payloads.

```sh
QT_QPA_PLATFORM=offscreen python -W error::ResourceWarning -m unittest discover -s tests -v
```

Qt GUI tests skip explicitly if optional Qt is absent. See versioned validation and
recorded test results for actual counts, platform limits and packaging blockers.
See [capabilities](docs/CAPABILITIES.md), [research](docs/RESEARCH.md),
[architecture](docs/ARCHITECTURE.md), and [roadmap](docs/ROADMAP.md).

## Licences

Original app source: MIT. Windows binary bundle: Python notices plus LGPLv3
Qt/PySide/Shiboken and third-party notices; exact QtBase/PySide corresponding source
archives are included offline and shared libraries are replaceable. See
THIRD_PARTY_NOTICES.md and [source/replacement information](docs/SOURCE-ACCESS.md).
No warranty; no device-tested recovery or universal unlocking claim.
