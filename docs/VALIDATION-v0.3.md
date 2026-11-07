# v0.3 validation — 7 November 2026, 17:27 IST

## Observed results

- Shared Linux x86-64 computer, CPython 3.13.5; Qt/PySide6-Essentials/Shiboken
  6.10.3 from the existing isolated Linux test environment. Python 3.11+ remains
  the source target, not a claim of running every Python/platform combination.
- `QT_QPA_PLATFORM=offscreen python -W error::ResourceWarning -m unittest discover
  -s tests -v`: **84 passed in 0.638 seconds**. Full output:
  `TEST-RESULTS-v0.3.txt`. Existing 58 tests retained; 26 added this release.
- `python -m compileall -q openfonerecover tests packaging`: passed.
- CLI version/help: 0.3.0 / all commands parsed. Pure planner, synthetic backup
  inventory/export and recovery-output parser smoke: passed; see
  `SMOKE-RESULTS-v0.3.txt`. No actual USB/native tool call was made.
- GUI constructed/rendered offscreen on Linux; actual planner screenshot saved
  separately as `openfonerecover-v0.3-linux-planner.png`. Illustrative symptom,
  unknown authorization/backup context, no phone/device metadata displayed. Not
  a Windows screenshot, real diagnosis or simulated successful unlock.

New coverage: query fields/modes/identity limits, malformed/duplicate/oversized
output, sensitive-field exclusion, exact query arguments, missing tool, access
failure, timeout, cancellation; all planner symptoms, unknown/unauthorized context,
preservation/erase/offline/SIM/hardware warnings, bad values, no subprocess in
planning, CLI and GUI actions; historical Windows-bundle builder disabled for
this source-only release. Existing malicious backup/path/symlink/overwrite tests
and threaded-GUI cancellation tests remain passing.

## Not validated / not implemented

No physical iPhone, Windows computer, installed irecovery device query, real
Windows PnP/driver, actual encrypted backup, restore or lock removal was tested.
Adapters use mocked native outputs in tests; plans are conditional manual
guidance, not verified lock identification. Qt cannot currently load in the
historical Wine Windows payload; Wine is not Windows certification. NSIS/proxy
blocker remains and was not retried. There is no v0.3 Windows installer or
patched portable bundle. Runtime core is local-only; no telemetry/network paths
added. Build scripts are historical; bundle generation refuses this version.

The compact source ZIP is independently extracted and tested before delivery;
its external SHA256/size and independently-extracted test result are reported
with the artifact rather than embedded as a circular self-hash. See
`UPGRADE-v0.3.md` for source-only installation in a fresh folder/venv. Previous
release artifacts are preserved; no remote repository/publication or device
change was performed.
