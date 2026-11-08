# v0.8.2 private experimental unsigned Windows build

## Fixed behavior
All four combined detection entrypoints query fresh normal and Recovery observations.
Previous firmware preparations, target rows and details are cleared before rescanning;
failed scans cannot leave old targets available as current. Recovery success has a
separate row even with no normal devices. An Apple USB PnP candidate is not an
observed Recovery identity and never authorizes firmware installation. Sanitized
errors distinguish tool/runtime loading, native access, unavailable interface,
timeout, parse, encoding and launch failures without echoing raw native identifiers.
Changing Home symptom preferences retains connection diagnostics and actionable help.
`iPhone17,2` is the internal identifier of iPhone 16 Pro Max, not an iPhone 17.
Selectable observations are numbered and multiple targets require explicit selection.

## Simple but still explicit erase approval
Choose local IPSW, check device, choose ERASE, then review the separate warning
naming phone, firmware/build/file and operation. Click **Erase and proceed** or
**Cancel**. Cancel is the default and Escape action; Return and closing the dialog
cancel. Choosing ERASE alone does not grant approval. No long GUI phrase is required.
CLI confirmation remains typed; the installed EXE remains GUI-only.

Approval binds the original session, exact hardware/ECID, complete firmware hash,
backend/tool hashes, operation and five-minute authorization ages. Changed preparation,
file/device/backend, duplicate clicks and expired sessions are rejected. Expected
normal-to-Recovery delegation does not extend original authorization ages or transfer
approval to a different backend. A fresh same-hardware Recovery observation can replace
unavailable normal metadata; an entry-command failure still blocks flashing. Expiry
never kills an already-started restore. These checks are not an atomic OS transaction
or protection against privileged concurrent memory/filesystem modification.

## Native Windows access and source
Uses the unchanged pinned six-tool secure stack, native commit
01f35d088ae5b86460df46a93b2b09a8150eb658, successful native run 42448273147,
ofr-tls-apple-2 profile, 37 EXE/DLL fingerprints, eight pinned upstream projects,
20 complete runtime source packages and corresponding licenses/source archives.
Matching native-corresponding-source.zip SHA256 remains
c08d7a7452ff3fddb77a540462c93f6101798a177d322f387e00ca9df945a09e.
Windows Recovery access uses upstream native SetupAPI/Apple interface registration,
not a libusb requirement. Do not use Zadig, force WinUSB, replace drivers or disable
security as a generic repair. Compatible official Apple Devices/iTunes access, cable
and services remain prerequisites; this app does not install proprietary drivers.

## Validation and limits
Linux suite has 357 passing tests, including the actual Qt confirmation modal and
asynchronous workers with every USB observation/changing command MOCKED. Source and
Windows acceptance requires independent extracted-source tests and actual Windows
Server 2022 suite, frozen GUI, install/installed GUI/uninstall outside checkout with
spaced paths and stripped native PATH. Exact completed counts, app commit, run,
asset sizes and hashes are recorded in the published release validation JSON; this
document describes required gates and does not claim unperformed Windows validation.

No physical phone or real IPSW was supplied. No real Recovery entry, flash,
activation, jailbreak or normal boot has been tested here. Windows no-device probes
validate launching and errors, NOT successful USB access on the user's PC. Backend
completion is not proof of normal boot, usability or activation. Keep Data is inspection
only, no preserving update. Jailbreak is compatibility checking only. No account-lock
bypass, unsigned downgrade or forced incompatible/custom-firmware boot is supplied.

Apple hardware compatibility and restore authorization are distinct. Public metadata
retrieved 8 November 2026 lists iOS 26.4.1 build 23E254 for iPhone17,2 but unsigned;
this third-party cached status is not a live Apple signing test. Running it months ago
does not establish current authorization. The actual user IPSW has not been inspected.
DEVICE_INACCESSIBLE precedes a demonstrated signing rejection; fixing UI detection does
not prove Apple authorization or repair an unobserved physical connection problem.

For PC diagnosis share only sanitized status/category, Windows version, model/current
mode and whether Apple Devices recognizes Recovery; do not share ECID/serial/UDID or
credentials. See [prior prerequisites/licensing](WINDOWS-v0.8.md),
[retained expiry fixes](WINDOWS-v0.8.1.md), and [operations](OPERATIONS-v0.8.md).
