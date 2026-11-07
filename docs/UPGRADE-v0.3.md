# v0.3 source-only upgrade — NOT a Windows installer patch

The v0.1/v0.2 release archives, v0.2 Windows preview and four delivery chunks remain
unchanged. This release is a compact **new source ZIP**, not a replacement Windows
binary, not a setup EXE and not evidence that the earlier Qt DLL-loading issue is fixed.
Do not copy random files into the old portable bundle and call it a validated upgrade.

Extract the v0.3 source ZIP into a separate new folder. With a supported Python 3.11+
installation, create a new environment and install from source:

```
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: . .venv/bin/activate
python -m pip install ".[gui]"
python -m openfonerecover --version
python -m openfonerecover gui
```

This requires an appropriate Python/Qt/platform environment; it does not fix a missing
Windows system/native DLL or Apple USB driver. Core planner/backup CLI has no external
runtime dependency. Examples:

```
python -m openfonerecover plan --condition passcode_disabled --owner yes --backup no
python -m openfonerecover plan --condition sim_pin_puk --owner yes
python -m openfonerecover plan --condition no_cellular_plan --activated unknown
```

No plan contacts anyone or changes a device. Never provide account passwords, device
passcodes, SIM PINs or PUKs to the planner. Model/iOS labels are optional non-secret
context and are never treated as a support/bypass guarantee.

Optional explicit read-only query: `python -m openfonerecover recovery-info` requires
a trusted separately installed `irecovery` from libirecovery. The app issues only
`-q`; no mode switches/reboots/pairing/restore. It is NOT automatically run during
normal device refresh. No physical query was run in this release's validation.
Failure remains unknown access/driver/absence context, never an inferred lock diagnosis.

Linux CPython 3.13.5 / Qt 6.10.3 offscreen tests are actual validation; Windows/device
paths are mocks only. Remaining Windows gates: resolve/reproduce the v0.2 QtCore DLL
load issue on real Windows, native dependency/driver verification, then actual launch
and installer/uninstaller tests. Compiler/proxy failure remains unretried. The legacy
v0.2 packaging script is version-gated to prevent mislabelling v0.3 source as an old
Windows build. No new large Windows payload or proprietary tool binary is supplied.
