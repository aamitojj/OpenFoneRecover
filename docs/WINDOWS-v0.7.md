# v0.7 Windows validation and native dependency evidence
Real Windows Server 2022 CI installs pinned dependencies, executes tests, freezes
Qt essentials, checks AMD64 PE payload, constructs/renders all seven views with
synthetic firmware only, compiles unsigned per-user Inno installer, installs it
in isolated runner-temp, repeats frozen GUI smoke and uninstalls. No phone or
real IPSW and no device-changing command; all operation tests use mocks.

Native stack is built separately from exact official pins with official MSYS2
UCRT64 packages and reviewed TLS patches; only --version/--help probes in CI.
The runtime JSON `native_restore_backend_bundled` is the distribution truth, not
an assumption that committing a recipe finished the build. With no successful
native artifact input it is false; active operation clearly requires the secure
build. Driver/trust/USB support remains external and physically unvalidated.
Native build: https://github.com/aamitojj/OpenFoneRecover/actions/workflows/native.yml
App build: https://github.com/aamitojj/OpenFoneRecover/actions/workflows/windows.yml
See release notes for actual run URLs and hashes. Do not infer physical-iPhone
restore or activation success from Windows mock/GUI/install tests.

Verified app run: https://github.com/aamitojj/OpenFoneRecover/actions/runs/42443934133
App source commit 7d626084380c61fd45517e83c843573e7319f4cb.
Linux CPython3.13.5/Qt6.10.3: 246 tests pass, zero skips; independently extracted
source ZIP also 246 pass. Windows outcome and exact installer hash are recorded
in release validation JSON. The initial installer is NOT native-bundled.
Native run42443786977 successfully built/installed libplist, glue and libusbmuxd,
then libimobiledevice configure required libtatsu>=1.0.3 earlier in the graph.
The followup changes source build order only (libtatsu before libimobiledevice),
not application execution code or a bypass of configure prerequisites.

Native run42444153620 compiled and installed ALL eight pinned upstream projects
(including patched libtatsu/activation and idevicerestore). Distribution staging
then failed closed on WLDAP32.dll, not compilation. Microsoft documents this as
the Windows OS LDAP library (https://learn.microsoft.com/en-us/windows/win32/api/winldap/nf-winldap-ldap_init).
The exact OS-DLL allowlist now includes wldap32.dll only; unknown non-OS DLLs
still fail. This does not yet prove the final native artifact/help/runtime/source
closure: those gates must complete in the subsequent source build.

Final native source build SUCCEEDED:
https://github.com/aamitojj/OpenFoneRecover/actions/runs/42444935608
Native build recipe commit cffca28eb0f72ce08b8222c067acb3e8511c9b78.
The bundled installer workflow must consume that immutable same-repository
artifact. Frozen and installed no-device smokes rehash every native tool/DLL,
accept the strict activation/restore help/version contracts and independently
execute --version for all five tools, recording actual observations/profile in
JSON. These checks do NOT activate/restore/query a phone. Matching complete
native-corresponding-source.zip is mandatory as a release asset. Release
validation JSON records the final application build/installer outcome.
