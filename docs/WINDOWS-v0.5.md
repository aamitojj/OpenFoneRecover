# v0.5 Windows distribution and evidence

Target: Windows 10 (1809+)/11 x64. Installer is unsigned, per-user, no admin request.
Do not disable Windows/antivirus protections; verify origin/hash and respect OS
warnings. Hardware/device support is not established by installer success.

GitHub Actions uses a real windows-2022 runner, CPython 3.12.10, pinned
PySide6-Essentials/Shiboken 6.10.3 and PyInstaller 6.16.0. It runs unit/offscreen Qt
tests, builds a replaceable onedir runtime, smoke-renders the frozen and installed
GUI without scanning USB, and tests isolated silent install/uninstall. Exact CI
outcome and installer hash must be read from the workflow run/artifact, not assumed.
No actual iPhone is attached to GitHub runners. Windows 10/11 end-user hardware,
USB drivers, locked/trusted device paths and real firmware remain untested.

## Source/licences and replacement

Original app MIT source/build scripts are bundled as app-source.zip. Qt/PySide/
Shiboken are dynamically linked LGPLv3 components, Copyright The Qt Company Ltd.
and contributors. Modification and reverse engineering for debugging modified
libraries are permitted; there is no contractual prohibition. The installation's
_internal/PySide6 and _internal/shiboken6 shared libraries can be replaced with
compatible modified versions. Keep ABI/architecture/Qt plugins consistent, close
the app before replacement, and rebuild using the included workflow/build scripts
for larger changes. No signature/anti-tamper check blocks compatible replacement.

Complete pinned QtBase and PySide/Shiboken corresponding source archives are
provided offline under third_party_sources, with hashes from packaging/source-lock.json.
Extracted upstream licence/attribution files are under LICENSES. Python licence and
installed-distribution notices are also included. QtBase contains its third-party
component notices. PyInstaller uses GPLv2 with bootloader exception permitting
application distribution; its documentation: https://pyinstaller.org/en/stable/license.html
No proprietary Apple driver or third-party USB binary is bundled.

Backup exports must be saved outside installation and source backup directories.
Uninstall removes registered installed files, not arbitrary backups/exports. No
recursive user-data cleanup or telemetry. The installer does not auto-launch the
app; launch checkbox is optional and unchecked. Test install/uninstall only touches
a dedicated fresh runner-temp directory, never a real device or user backup.

Primary packaging evidence opened 7 November 2026 (IST):
- https://raw.githubusercontent.com/actions/runner-images/main/images/windows/Windows2022-Readme.md
  (image 20261101.353.1 lists Inno Setup 6.7.1; workflow checks actual compiler)
- https://jrsoftware.org/ishelp/topic_setup_privilegesrequired.htm
- https://pyinstaller.org/en/stable/usage.html
- https://raw.githubusercontent.com/pyinstaller/pyinstaller/v6.16.0/doc/license.rst
- https://doc.qt.io/qtforpython-6/deployment/deployment-pyinstaller.html
  (contains historical March 2021 Qt6 limitation text; not treated as current
  proof. Real runner/frozen GUI results are the validation gate. Its suggested
  global package deletions were not followed.)

## First real-runner findings

Initial real Windows run exposed an SQLite URI bug (missing explicit `uri=True`)
and inconsistent Windows stat/fstat ctime meanings. Fixed by explicit URI mode
and comparing handle timestamps to handle timestamps, path timestamps to path
timestamps, retaining same-file identity and full digest checks. No check was
skipped or weakened to fake success. Primary CPython report:
https://github.com/python/cpython/issues/157671 . Native-only discovery unit tests
now target native_discover directly instead of accidentally querying actual PnP
on Windows; separate mocked Windows-fallback tests remain.

A second real Windows run passed the SQLite/timestamp checks but exposed Windows
8.3 path alias comparison in install-directory export protection. Paths now
canonicalize only AFTER symlink/junction rejection, and frozen-app exports also
check the executable installation root. The hostile ZIP-name fixture now writes
a raw backslash name explicitly because Windows ZipInfo otherwise normalizes it
to a slash before writing; the inspector's refusal rule itself remains unchanged.

The raw-name regression then exposed ZipInfo read-time normalization as well:
Windows can turn a stored backslash into a slash while preserving orig_filename.
Inspector now rejects any orig_filename/filename discrepancy before using names.
This fixes a real cross-platform ambiguous-name acceptance, not merely the test.
