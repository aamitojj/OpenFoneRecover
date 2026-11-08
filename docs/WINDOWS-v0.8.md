# v0.8 actual Windows validation contract
Windows Server2022, pinned Python3.12.10/Qt6.10.3/PyInstaller6.16 and Inno.
All old security/core tests retained; actual device-changing runners remain mocks.
QtTest exercises Home cards, real navigation/file-picker injection, asynchronous
preflight, visible erase choice, stale-input invalidation and typed-consent refusal.
Normal transition tests cover missing/changed target, board/chip/ECID, timeout,
entry failure, file/DLL/tool tamper, keep refusal and actual argv via mock runners.

Both frozen and installed GUI run from OUTSIDE source paths containing spaces.
Installation itself uses a target path containing spaces. PATH is temporarily
limited to Windows directories for app smokes (restored for build tools). Native
paths derive from frozen executable, never cwd. Six actual --version probes and
strict activation/restore help/hash/profile checks run. Additionally idevice_id -l,
Windows PnP and irecovery -q perform read-only no-device probes; statuses and zero
counts only are recorded, not private identifiers. Missing Apple service/driver
on runner remains an observed diagnostic, not claimed to be working on a phone.
No activate/restore/enter-recovery command runs in CI. Installer compile, actual
install, installed GUI and uninstall must all succeed before delivering an EXE.
Matching native-corresponding-source.zip must be attached to experimental release.
Use release validation JSON for exact successful commits/runs/hashes/test counts;
committing this workflow by itself is NOT proof of Windows or device success.
