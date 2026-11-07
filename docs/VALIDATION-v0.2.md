# v0.2 validation — 7 November 2026 (IST)

## Scope

Only local Linux and a bounded existing-Wine compatibility smoke were available.
No actual Windows machine, physical iPhone, real backup, signing key or CI account.
Nothing was installed on a user's computer. No device was modified.

- Linux CPython 3.13.5; isolated PySide6-Essentials/Shiboken/Qt 6.10.3 environment.
- Windows payload: official CPython 3.14.10 embeddable x64 and official pinned PyPI
  PySide6-Essentials/Shiboken 6.10.3, minimal Core/Gui/Widgets/qwindows subset.
- NSIS compiler absent; normal Debian apt update/install failed HTTP 500 via network
  proxy. No installer EXE compiled, no sign-check bypass or alternative network route.

## Automated validation

Final exact test count and timing: TEST-RESULTS-v0.2.txt. Includes all 29 v0.1 tests,
17 detailed discovery/PnP cases, 6 actual offscreen Qt GUI tests, and 6 cancellation/
packaging/install-directory safety cases: **58 tests**, all required to pass.
Expected offscreen plugin warnings (`propagateSizeHints`) are not device/GUI failures.
The missing-backup CLI test intentionally prints an error.

GUI checks: construction of all three views, no demo device rows, background backup
load, literal case-insensitive search, row selection, actual synthetic file export,
error recovery, refresh status, event-loop responsiveness, rejection of a second job,
cooperative cancellation and closing without destroying a live worker.

Device checks: actual returned ProductType/DeviceName/iOS, unknown product and iPad
handling, missing identity tool, trust/service error, malformed ID/plist/JSON, timeouts,
PnP singleton/empty/duplicate/non-Apple filtering, driver issue vs query error vs no
visible device, constant read-only PowerShell command, Windows fallback selection.
All device results are mocked tests, not real connected hardware claims.

Core safety tests cover path traversal, symlinks and junction refusal logic, overwrite/
source overlap, encryption/corruption/sidecar refusal, read-only SQLite, missing payload,
deterministic fixtures, cancellations with partial output and no success receipt,
source content unchanged, and bundled install-tree export refusal. Windows junction
behavior itself remains untested on actual Windows.

## Windows packaging checks vs execution

- Runtime and wheel SHA-256 values compared to official Python manifest/PyPI JSON.
- Exact QtBase and PySide/Shiboken source archives included offline; QtBase also
  compared to official MD5 list (weak checksum); their SHA-256 values pinned locally.
- **43 native payload files** have real PE signatures and AMD64 machine headers.
  Full import inventory is PE-REPORT-v0.2.json; Windows system/Visual C++ prerequisites
  remain external. No Linux ELF is renamed to .exe.
- Payload per-file hash/size manifest, ZIP integrity, source-archive licence presence
  and independent source-ZIP tests are checked before delivery.
- The source contains a scoped per-user NSIS installer/uninstaller recipe. It is not
  compiler/runtime-tested and no setup EXE exists. Scope is fixed per-user versioned
  path, exact staged file deletion only, no recursive unknown-file removal.
- Wine 10.0 smoke: official bundled Windows Python 3.14.10 and SQLite imported;
  **QtCore import failed: DLL load failed / module not found**, exit 1. No success
  claim, no downloaded DLL repair/workaround, and no real Windows validation inferred.
  Wine's output is retained in WINE-SMOKE-v0.2.txt. Missing runtime/system DLLs and
  Windows environment compatibility must be tested on the target OS.

## Remaining release gates

Obtain working sanctioned NSIS compiler access to compile the installer; then actual
clean Windows 10/11 x64 install/launch/uninstall and user-file-retention tests, Microsoft
runtime prerequisite verification, Apple-driver/PnP queries and authorized device
identity tests. No universal bypass can be promised. UI functionality is real on the
Linux offscreen test path, but Windows bundle remains an unvalidated preview.
