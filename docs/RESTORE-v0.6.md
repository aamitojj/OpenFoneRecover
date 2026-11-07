# v0.6 experimental signed ERASE execution

Research inspected 7 November 2026. No physical phone or real IPSW was used.
This is REAL optional native-backend execution code, not a simulated success.
Do not confuse mocked tests with a successful device restore.

## Implemented transaction

1. Read-only scan/query; choose an actual recovery observation and local IPSW.
2. Select Erase (not consent), run local inspection, then Prepare experimental
   ERASE session. Requires exact observed iPhone ProductType, hardware model,
   ApChipID >=0x7000, ApBoardID, nonzero ECID, ordinary Recovery/DFU mode.
   Generic Windows USB, manual identity, normal-mode UDID-only, WTF, Port DFU,
   KIS and legacy pre-Image4 devices cannot authorize this operation.
3. Exact unambiguous Customer Erase Install (IPSW)/Erase identity required.
   Duplicates for model+variant are rejected even when chip IDs differ, because
   upstream's selector uses model+variant rather than our manifest index.
   Manifest Path references must be safe existing archive files. This does NOT
   validate component signatures, CRCs, completeness or firmware authenticity.
4. Installed tools are resolved to absolute paths and fingerprinted. Source-reviewed
   help/version queries return before USB startup. Required capabilities include
   ecid, erase, variant, no-input, plain-progress, logfile and cache-path;
   modern version output must expose libirecovery >=1.3.0 and libtatsu >=1.0.4.
   The recorded version/hash is provenance, NOT binary authenticity attestation.
   The user must install trusted builds, not arbitrary lookalike executables.
5. Separate typed acknowledgement names model, full ECID (shown locally in the
   consent dialog only), firmware build, full SHA256, irreversible loss without
   a backup, and Activation Lock possibly remaining. Five-minute, single-attempt
   in-memory session; changes/refresh/expiry require new preparation/consent.
6. Full IPSW metadata+hash revalidation, tool hashes, fresh targeted read-only
   `irecovery -i ECID -q`, exact identity AND mode comparison, and final file stamp
   check occur before spawn. Session consumed even on a failed attempt.
7. Real subprocess argument array, shell=False, --ecid, --erase, exact --variant,
   --no-input, --plain-progress, --logfile NONE, private temporary --cache-path,
   absolute local IPSW. No custom, pwn, server override, tickets, skip-baseband,
   ignore-errors, latest download or no-action flags. Upstream performs its normal
   Apple TSS/personalization/restore protocol; secure boot remains enforced.
8. Active process has no automatic timeout/kill, no interactive stdin, separate
   process group. UI cancel/close waits instead of terminating. Parent CLI Ctrl-C
   does not intentionally kill the child; do not unplug, force-close or interrupt
   power. Private temporary extraction/cache survives until child completion.
   Numeric progress only and classified error messages are shown; raw output
   withheld, bounded/throttled, no raw identifier-bearing logfile saved.
9. Exit nonzero => BACKEND_FAILED. Exit zero => BACKEND_COMPLETED, NOT verified
   repair, usable phone, data preservation, activation or lock removal.

## Keep My Data

Remains disabled for execution. Local update preflight works, but no physically
validated non-erasing update contract exists. Upstream default may fall back to
Erase if Upgrade identity is absent; we NEVER use that default. Exact --variant
has a fail-on-no-match branch in reviewed source, but is not advertised as a
proven data-preservation solution. No automatic keep-to-erase switch.

## Optional native dependencies — NOT bundled in installer

Current trusted upstream idevicerestore plus irecovery must be installed on PATH.
The app checks required flags/version; installing an old executable is not enough.
Official MSYS2 packages were investigated:
https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-idevicerestore
https://packages.msys2.org/packages/mingw-w64-clang-x86_64-libirecovery
They currently list idevicerestore 1.0.0-4 and libirecovery 1.2.1-1; those do NOT
satisfy our reviewed modern contract. No unofficial executable bundles were used.
Upstream supports Windows builds using MSYS2, but current source requires
libirecovery >=1.3.0, libimobiledevice >=1.4.0, libusbmuxd >=2.0.2,
libplist >=2.6.0, libtatsu >=1.0.4, plus glue/curl/OpenSSL/libzip.
Building/licensing that pinned native stack and hardware/driver validation is a
separate gate; this release deliberately does not redistribute outdated binaries
as though modern support were validated. Follow upstream's build prerequisites:
https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/README.md
No proprietary Apple drivers are bundled or modified. Official Apple Devices/iTunes
installation and a compatible upstream USB driver stack are external prerequisites.
No driver/security setting changes are made by this software.

## CLI

`firmware-inspect` and `recovery-prepare` remain read-only. `restore-prepare FILE
--ecid 0x...` freshly observes the selected target and returns a NON-EXECUTED,
redacted preparation summary. `restore-run FILE --ecid 0x...` independently
re-prepares, requires an interactive terminal and exact separate typed consent.
There is no --yes option, saved authorization or pipe-based unattended erase.
Legacy unbound `recovery-execute` intentionally errors; it is not a backdoor.
GUI uses the same executor. Selecting a file/preference never runs restore.

## Source evidence / licensing

Pinned primary C source (flags, --variant exact match at 1047, no-input,
version/help early return, main dispatch, TSS; line numbers are this snapshot):
https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/idevicerestore.c
Restore options and normal signed restore protocol:
https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/restore.c
Targeted irecovery -i ECID -q / version behavior:
https://github.com/libimobiledevice/libirecovery/blob/3301fe7d834a485b368cd7edf20f7535d6d598b4/tools/irecovery.c
Apple signed software / device-personalized authorization:
https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web
Restore erases: https://support.apple.com/en-us/118106
Activation Lock owner route: https://support.apple.com/en-us/108934
Upstream README declares LGPLv3; some files carry LGPL2.1-or-later notices.
libirecovery carries LGPL2.1 notices. No upstream native binaries/code are bundled
by this integration. Future redistribution requires component-level licence,
source/build and dynamic-library replacement compliance. App original code MIT.

## Remaining limits

No hardware validation; no guaranteed supported model/iOS matrix. Apple signing,
network, USB drivers, disk space and upstream device support can fail. No custom
or unsigned firmware, activation/account/MDM/carrier bypass, hardware repair or
protected-data extraction. Local ZIP metadata is untrusted; obtain official stock
firmware. File hashes do not prove authenticity. Path/hash checks are NOT an OS
sandbox; hostile local file/DLL/process swaps, crash, disconnect, power loss and
race between validation and native pathname open cannot be eliminated here.
Native DLL dependency integrity is not independently attested by this adapter.
Never test on a phone without separate informed authorization and loss acceptance.
