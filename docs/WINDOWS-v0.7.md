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
