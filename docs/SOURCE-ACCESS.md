# Corresponding source, licensing and shared-library replacement

The Windows portable distribution uses unmodified Qt/PySide/Shiboken libraries under
LGPLv3, not a proprietary Qt commercial licence. Copyright The Qt Company Ltd. and
other contributors; individual third-party notices also apply. Original application
source is MIT. There are no restrictions on modifying the library portions or reverse
engineering for debugging those modifications. No trademark endorsement is implied.

## Included offline source and licences

- `third_party_sources/qtbase-everywhere-src-6.10.3.tar.xz`: exact released QtBase source,
  including Core, Gui, Widgets and Windows platform plugin source/build scripts.
- `third_party_sources/pyside-setup-everywhere-src-6.10.3.tar.xz`: exact released
  PySide/Shiboken source/build scripts.
- `LICENSES/`: verbatim licence/copyright/notice files extracted from those sources,
  including LGPLv3 and GPLv3 plus third-party notices.
- `LICENSE.txt`: unmodified embedded CPython licence and included notices.
- Original app `.py` source remains directly accessible in `openfonerecover/`.
  Full tests/packaging scripts/docs accompany the separate app source ZIP.
- `windows-lock.json` and `source-lock.json`: artifact URLs, upstream hash evidence
  where available and recorded SHA-256 values. Source archives are not executed.

No upstream Qt code was changed. The deployed wheel subset omits Designer/QML/tools
and unrelated bindings: only Core/Gui/Widgets native modules and qwindows plugin are
used. Extra Microsoft redistributable DLLs from Qt wheels are not deployed; target
machines need the official compatible x64 Visual C++ runtime. CPython's original
runtime distribution is retained with its own licence.

## Public upstream source locations (same versions)

https://download.qt.io/official_releases/qt/6.10/6.10.3/submodules/qtbase-everywhere-src-6.10.3.tar.xz
https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.3-src/pyside-setup-everywhere-src-6.10.3.tar.xz
https://www.python.org/ftp/python/3.14.10/Python-3.14.10.tar.xz

Qt build instructions: https://doc.qt.io/qt-6/build-sources.html
Qt for Python source build: https://doc.qt.io/qtforpython-6/building_from_source/index.html

Use the source archives' versioned build instructions, an appropriate Windows x64 C++
toolchain and compatible Python/Qt versions. The app makes ordinary dynamic calls;
it does not require a vendor signature, hash allowlist or licence token to load
interface-compatible modified libraries.

## Recombine / replace

Work on a copy of the app folder. Rebuild the chosen library to the same ABI and
architecture; replace the relevant `.dll`/`.pyd` files under `PySide6/` and/or
`shiboken6/` (and `PySide6/plugins/platforms/qwindows.dll` when modifying that plugin).
Keep dependent libraries ABI-compatible. Source changes to the app can be edited in
`openfonerecover/` directly. Bundled `python314._pth` explicitly includes the app root;
launch.cmd/pythonw.exe loads from those local directories. The software does not
freeze, obfuscate, verify or prevent replacement. A broken ABI may prevent launch;
retain the original copy to recover. User-owned backups/exports must stay outside
this folder. Rebuilding Qt itself was not tested here.

This source and installation information travels with the binary bundle, not merely
an unfulfilled promise to obtain it later. Keep it and all notices when redistributing.
Redistributors must review their exact final combination, changes and obligations;
this is an engineering compliance record, not a legal opinion.

## v0.7 native source access
If native runtime is bundled, release MUST additionally provide native-corresponding-source.zip (exact upstream tarballs, modified files, recipe, matching official MSYS2 DLL package source archives). Binary source-access notice points to private v0.7 release; distribute source equivalently with any redistributed binaries. Missing sources gate bundle creation.
