> Historical v0.2 binary/build record. v0.3 is SOURCE ONLY; see UPGRADE-v0.3.md. No Windows DLL fix or new installer is claimed.

# Windows v0.2 distribution and build status

Target: Windows 10 version 1809 or newer / Windows 11 **x64**. Not Windows 7,
32-bit Windows, ARM64 native, macOS or Linux binaries. Target compatibility is based
on upstream requirements and payload inspection, not an actual Windows test.

## What was actually produced

A self-contained **portable Windows x64 ZIP**: official CPython 3.14.10 embeddable
runtime plus a minimal Qt/PySide/Shiboken 6.10.3 Widgets subset and original app source.
No separate Python install, pip or package downloads are needed on the target machine.
It is a preview, not production-certified software. No actual iPhone was available.

A genuine NSIS installer build kit is included in the separate source ZIP. **No
OpenFoneRecover setup EXE was compiled on this host.** The Linux NSIS compiler was
absent. Normal `apt-get update` and `apt-get install nsis` failed fetching Debian
packages with HTTP 500 from the environment's network proxy. Signature checks were
not disabled and the failed network route was not circumvented. The kit is not a
fake EXE; bundled python.exe/pythonw.exe are genuine upstream Windows runtime files,
not an app installer. No signing certificate exists.

## Portable launch

1. Extract the entire ZIP to a private folder, e.g. a new folder under your user
   profile. Do not launch from inside the ZIP. Keep the folders together.
2. Double-click `launch.cmd` (calls bundled `pythonw.exe -B -m openfonerecover.desktop`).
   The app startup exception handler shows a visible error if Qt cannot load.
3. `console.cmd --help` exposes the CLI. To capture a startup problem manually:
   `python.exe -B -m openfonerecover.desktop` from the extracted folder.
4. Store backups and exports **outside the app folder**. The bundled app rejects
   exports into its own installation tree. Portable removal is manual deletion of
   the extracted app folder only; keep all user data elsewhere first.

Qt native prerequisite: Microsoft Visual C++ 2015–2022 or newer compatible **x64**
runtime providing MSVCP140, MSVCP140_1 and MSVCP140_2. This bundle deliberately does
not redistribute extra Microsoft runtime files taken from the Qt wheel. Install
only Microsoft's official redistributable when missing; organizational admin policy
may require help. The unmodified CPython package includes its own runtime files.

Official Microsoft prerequisite documentation:
https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

The payload imports Windows system DLLs (including ICU); static PE/import checks
cannot prove every target has the needed OS components. Actual launch on clean
Windows 10/11, including missing-runtime messaging, is still a release gate.
Unsigned/new programs may trigger Windows security warnings. Do not disable Windows
security or ignore a security product's assessment on our say-so. Verify hashes and
source, or wait for a signed, independently Windows-validated release.

## Detection

Windows fallback uses only built-in Windows PowerShell `Get-PnpDevice -PresentOnly`,
filtered to USB VID_05AC. No ExecutionPolicy bypass or device state modification.
Candidates are labelled **Apple USB device (model unavailable)**, never automatically
“iPhone”. Apple makes iPads, iPods and other USB products; composite interface rows
can duplicate a physical device. Instance IDs/serials are not model names or proven
UDIDs. A visible interface is not proof of trust, activation, usable backups or data
access. A PnP failure is reported as a failure, not “no device”.

Optional detailed identity uses separately installed, trusted libimobiledevice
`idevice_id -l` then `ideviceinfo -u <validated UDID> -s -x`.
`-s` uses a simple connection to avoid automatic pairing. No pairing command runs.
Only actual ProductType/ProductVersion/DeviceName values returned by that backend
are displayed. ProductType stays a raw identifier (e.g. iPhone15,3); no marketing-name
or “fully supported” guess. Missing/locked/untrusted/service failures stay explicit.
No unverified third-party USB tool or Apple proprietary driver is bundled.

For normal iPhone support, install/update Apple's official Apple Devices app or
appropriate iTunes device support; use a data-capable cable and check Device Manager.
Owner unlocking/Trust may be needed for protected services, but this app cannot bypass
that. Whether official Apple driver installers require elevation depends on Windows.
A deactivated SIM does not equal Activation Lock or a forgotten passcode.

## Reproduce portable payload / compile real installer

On a Linux/macOS build host with Python 3.11+ and official NSIS `makensis` installed:

```
python packaging/build_windows.py --work /absolute/new-build-directory
# Above builds portable ZIP; to additionally compile real setup:
python packaging/build_windows.py --work /absolute/another-new-build-directory --compile
```

The script uses pinned official URL/SHA-256 locks, verifies every downloaded artifact,
refuses to overwrite a stage, uses only a minimal Widgets binary subset and checks
all included native files are actual AMD64 PE. It does not execute the downloaded
Windows payload during staging. Downloads are bounded per file. Cached downloads can
be copied between build directories, but stages must be fresh. No signing, telemetry,
CI account or publication is involved. First build downloads about 157 MB including
upstream corresponding source archives (platform build tools are separate).

NSIS source proposes a fixed per-user `%LocalAppData%\Programs\OpenFoneRecover-0.2.0`
installation, no admin request, Start-menu/desktop shortcuts and a registry uninstaller
entry under HKCU. Existing nonempty install trees are refused. The uninstaller is
scoped to the fixed versioned install directory and marker, and deletes only the
explicit staged file list; unknown files are preserved, no recursive RMDir /r.
These installer behaviors are **source-reviewed, not compiled or runtime-tested here**.
Do not distribute a downstream build as tested until install/launch/uninstall and
retention of unrelated user files are verified on Windows.

Hashes in PAYLOAD-SHA256.json are informational and are not enforced at app startup;
users may replace interface-compatible shared libraries under LGPL terms. See
SOURCE-ACCESS.md and LICENSES. No encryption/password cracking, passcode/Activation
Lock/carrier/MDM bypass, firmware restore, erase, flashing or exploit module exists.
