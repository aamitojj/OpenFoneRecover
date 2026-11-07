# Windows v0.6 experimental installer

Target Windows 10 (17763+) / Windows 11 x64. Genuine unsigned per-user Inno Setup,
LocalAppData/Programs, Start menu shortcut, optional desktop shortcut, scoped
registered-files uninstaller; no admin or driver installation/security changes.
Do not disable Windows protections. No signing certificate available.

Python 3.12.10, PySide6-Essentials/Shiboken6 6.10.3, pinned PyInstaller6.16.0;
shared Qt libraries are replaceable, reverse engineering for debugging modifications
is permitted. LICENSES, THIRD_PARTY_NOTICES, original app-source.zip and exact
corresponding QtBase/PySide source archives are included offline. See
SOURCE-ACCESS.md for rebuild/replacement. No upstream USB executable/DLL/proprietary
Apple driver is bundled. Current native restore tools are an EXTERNAL prerequisite:
see RESTORE-v0.6.md. Old MSYS2 1.0.0/1.2.1 packages fail our modern contract.

Windows Server 2022 CI runs the full tests, frozen GUI construction/render smoke,
genuine installer install, installed GUI smoke and uninstall in isolated runner
temporary storage. All restore operations in tests are mocks: NO real phone or
real firmware restore. Exact outcome and version are recorded in run artifacts,
not inferred from workflow source or previous v0.5 evidence.
