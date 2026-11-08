## v0.5 Windows CI distribution

A Windows-native PyInstaller onedir / Inno Setup recipe is provided. Bundles include
Python/distribution licence notices, extracted QtBase/PySide notices, complete pinned
corresponding QtBase/PySide/Shiboken sources and original app/build source. Dynamic
libraries are replaceable; reverse engineering for debugging their modifications is
permitted. See docs/WINDOWS-v0.5.md. Earlier source-only sections are historical.

## v0.4 firmware source-only additions

New local inspector/planner code is original MIT, standard-library based. No Apple
firmware, upstream idevicerestore source/binary or new runtime dependencies bundled.
Upstream README LGPL-3.0; inspected C header LGPL-2.1-or-later: research evidence
only, not redistributed implementation. Future integration needs component review.
Existing optional Qt/library notices remain below.

# Third-party notices — v0.3 source update

v0.3 distributes only original source/docs, not a new binary runtime. Historical
v0.2 bundle information below remains applicable to that unchanged artifact.
New optional read-only `irecovery -q` adapter uses separately installed libirecovery
(LGPL-2.1); no code/binary from it is bundled. Competitors remain research sources
only. No proprietary, jailbreak, restore or exploit code is adopted.

Original OpenFoneRecover application code: MIT, see LICENSE. No proprietary FoneLab
code/assets or device unlock code is copied. No affiliation with Apple or Qt.

The Windows portable bundle includes official CPython 3.14.10 embeddable runtime
(unmodified except explicit python314._pth module paths), and selected shared
libraries/bindings from official PyPI PySide6-Essentials and Shiboken 6.10.3 wheels.
Qt/PySide/Shiboken: Copyright The Qt Company Ltd. and contributors; LGPLv3 selected
from the upstream offered licences. LGPL/GPL and third-party licence texts, exact
QtBase/PySide source archives and replacement information accompany the bundle.
See SOURCE-ACCESS.md and LICENSES; original CPython notices remain LICENSE.txt.
No extra Microsoft runtime DLLs from the Qt wheels are deployed. A compatible
Microsoft Visual C++ x64 runtime is a target prerequisite; no driver is bundled.

Libraries remain dynamic and replaceable, source is accessible, no anti-tamper hashes
are enforced at startup, and modification/reverse engineering for debugging library
modifications is permitted. No end-user restriction overrides these freedoms. All
corresponding source archives are included offline in the Windows bundle. Hashes,
exact artifact URLs and verification provenance are in packaging lockfiles. The
standalone app source ZIP does not duplicate large third-party binary/source archives;
its build script retrieves the same pinned, verified artifacts.

Optional separately installed libimobiledevice tools: upstream declares LGPL-2.1;
not bundled. Only `idevice_id -l` and read-only `ideviceinfo -u ID -s -x` are invoked.
No native USB binary or proprietary Apple driver is distributed by this project.

Other researched projects are NOT dependencies: pymobiledevice3 GPL-3.0;
iphone_backup_decrypt MIT plus BSD-3-Clause original-component notices;
iOSbackup has an LGPL classifier but exact grant needs clarification; libirecovery
LGPL-2.1. See docs/RESEARCH.md for revisions and caveats. No code from them is copied.

NSIS is a build-time tool; no NSIS installer was compiled on this host. Any downstream
compiled installer must retain the applicable NSIS stub/tool notices as required.
Review exact third-party terms before commercial redistribution. This is not legal advice.

## v0.7 optional native distribution
Source-reviewed official libimobiledevice stack, GPL/LGPL programs/libraries in separate native-tools directory only when CI bundling succeeds. Per-project licence texts and matching native-corresponding-source.zip must accompany binaries. Exact pins/patches/build recipe: packaging/native and docs/OPERATIONS-v0.7.md. No jailbreak or proprietary Apple driver code included.

## v0.8
v0.8 includes source-pinned libimobiledevice ideviceenterrecovery (LGPL2.1+) as sixth separate native program. Exact existing full libimobiledevice source archive and licence already supplied in matching native-corresponding-source.zip; no new proprietary code.
