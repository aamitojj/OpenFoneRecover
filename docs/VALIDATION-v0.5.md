# v0.5 validation — 7 November 2026 (IST)

## Actual Windows-native result

Private repository: https://github.com/aamitojj/OpenFoneRecover
Successful run: https://github.com/aamitojj/OpenFoneRecover/actions/runs/42374247851
Built app commit: f75a61ef2109d7f28b8db35387227b9650ef3579

- Real GitHub-hosted Windows Server 2022 x64, CPython 3.12.10, Qt/PySide6/Shiboken
  6.10.3. **153 tests passed in 6.573 seconds, no skips**.
- PyInstaller 6.16.0 built a native Windows onedir GUI. All **105** runtime native
  files verified AMD64 PE; payload manifest covers 472 files. No QtWebEngine.
- Actual frozen GUI construction/render + synthetic firmware preflight passed on
  Windows (`platform: win32`, app version `0.5.0`, six tabs).
- Inno Setup produced a genuine unsigned per-user setup EXE; its x86 PE bootstrap
  installs the AMD64 payload. No admin privileges requested.
- Actual silent installation into a dedicated fresh runner-temp directory,
  installed GUI construction/render/synthetic preflight, and uninstall passed.
  GUI smokes used Qt's offscreen platform on Windows, not an interactive end-user
  Windows 10/11 desktop or USB test. Uninstall did not touch a phone/user backup.
- Setup: OpenFoneRecover-0.5.0-win-x64-setup.exe, **106,501,107 bytes**.
  SHA256: ca615443ba596aa038f3d92c00b2933bd973798b18ad98b4b7f27616555940b7
- Full QtBase and PySide/Shiboken corresponding source archives plus original app
  source, Python/distribution licences and upstream notices bundled. Source hashes
  match source-lock.json. Shared libraries remain replaceable. No signing cert.

Windows tests and frozen/installed smoke reports are workflow artifact evidence.
The new Windows route was explicitly requested by the user; it did not retry the
failed local NSIS/proxy route or present old Wine results as Windows success.
Earlier failed runs are retained transparently: native-only tests inadvertently
queried PnP; SQLite URI, stat/fstat ctime semantics, Windows 8.3 aliases and read-time
ZIP-name normalization were fixed; no safety tests were skipped to force success.

## Linux/source validation

Linux x86-64, CPython 3.13.5, Qt 6.10.3: **153 tests passed in 1.280 seconds**, no
skips. Compile/import and actual offscreen No Backup Recovery rendering passed.
Screenshot is Linux/no-device, not a Windows screenshot or fabricated mobile scan.
Final compact source ZIP is independently extracted/tested before delivery; exact
ZIP SHA256/size and extracted test time reported externally (no circular self-hash).
The source ZIP's final documentation may be newer than the built-app commit; app
code is identical. Previous release artifacts are preserved and excluded from Git.

## Feature scope / remaining limits

No Backup Recovery supports one-click READ-ONLY discovery, exposed/minimized device
metadata, condition-specific guidance and local firmware preflight. It does not
perform active repair, erase, flashing, unlocking, encrypted data recovery or
hardware repair. Keep My Data is a preference, not a guarantee. Erase is not consent.

No physical phone, real IPSW or Apple signing transaction was tested. Windows
10/11 end-user desktops/driver configurations, actual USB/native tool behavior and
protected fields remain device/trust/driver-dependent. Generic PnP cannot provide
exact model/trust; unknown/unreviewed/sensitive metadata is withheld, not invented.
No “every detail” or single-click successful repair guarantee. Firmware execution
still requires separate verified target/file/backend/online authorization and
irreversible-loss consent gates. No device-changing operation occurred.
