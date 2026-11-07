# v0.6 current addendum

Optional real signed ERASE execution now lives in `restore.py`: see
[RESTORE-v0.6.md](RESTORE-v0.6.md) for the full current safety/research contract.
It requires modern external tools, fresh observed ECID/board/chip identity, full
file revalidation and separate typed loss consent. Keep-data execution remains
disabled; no physical restore was tested. GUI and CLI share the guarded executor;
active native process is never automatically killed on timeout/close/cancel.
The older notes below describe the earlier read-only/preflight implementation,
not the complete v0.6 execution capability.

# Device Recovery / firmware research — 7 November 2026 (IST)

## Fresh primary evidence, not a firmware compatibility service

1. Apple, **Secure software updates**, published 18 February 2021, opened this turn:
   https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web
   Only actively signed permitted operating-system builds may be installed through
   the supported process. Authorization uses component measurements, ECID and an
   anti-replay value; it is personalized to the device. A local IPSW and SHA256 do
   NOT establish current Apple authorization. Even cached/downloaded software
   requires Apple connectivity to complete personalization. No signing service is
   queried by OpenFoneRecover; no guessed signing status or stale all-model map.
2. Apple, **If you can't update or restore your iPhone or iPod touch**, published
   12 August 2026, opened this turn:
   https://support.apple.com/en-us/118106
   Finder / Apple Devices are the primary supported manual route; try Update if
   not tried already. Restore reinstalls iOS and erases all device data. Persistent
   failure or damaged buttons may need service. “Keep My Data” cannot promise
   access, repair, preservation or recovery of encrypted original data.
3. Upstream **idevicerestore**, current default revision returned by the connected
   GitHub read surface: `ae8cfb4aa919000b283a0fe7db96b1a321a010d3` (README updated
   11 September 2025; not a claim this is a tested installed executable version):
   https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/README.md
   https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/idevicerestore.c
   README and source/help read directly. The connector truncated the large source
   response, so the same pinned public raw source was read via WebFetch:
   https://raw.githubusercontent.com/libimobiledevice/idevicerestore/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/idevicerestore.c

## Observed upstream behavior and why no execution wrapper ships

- Upstream `--ecid` explicitly targets ECID; `--udid` works only in normal mode.
  The discovery path may select a device when not explicitly bound. USB presence
  is not an adequate target identity, ownership proof or lock-state diagnosis.
- `--erase` is explicitly full erase, not a repair quality level. Default update
  requests an upgrade build identity, **then falls back to the first identity for
  the hardware model when unavailable**. README explicitly warns that absence of
  Customer Upgrade Install can result in erase. This is NOT a safe keep-data default.
- `--variant` is real: it selects a variant with exact matching. A missing exact
  variant fails identity selection in the inspected path. This is a useful future
  fail-closed building block, but not proof of global data preservation, valid
  installed-backend behavior, device/version safety or transaction correctness.
  Our preflight requires exact variant AND matching RestoreBehavior and refuses
  ambiguous identities; it never shells out with a guessed preservation flag.
- The model selector compares `Info.DeviceClass` case-insensitively with the
  upstream hardware model. SupportedProductTypes is an additional product check.
  Component existence checking and device-derived TSS request construction happen
  later. Our local inspector does NOT substitute for these checks. It reports
  ApChipID/ApBoardID as untrusted identity claims, not verified live hardware.
- `--no-input` disables prompts/checks, and interactivity is also disabled when
  stdin/stdout are not TTYs. A GUI subprocess must NOT rely on backend prompts as
  an independent erase-consent gate.
- `--no-restore` means exit **after booting the restore ramdisk**: state-changing,
  not read-only. `--no-action` returns before manifest preflight but AFTER early
  discovery/WTF handling (including a possible DFU upload) and after optional
  download. Neither was executed. `--ipsw-info` has a distinct local print-info
  branch; we instead implemented an original bounded stdlib inspector and did not
  invoke any idevicerestore command, including help/version/dry-run, during work.
- No custom-firmware, signing-server override, exploit, ticket injection,
  ignore-errors or baseband-skip route is integrated or recommended.

**Execution decision:** supported erase/update paths exist upstream, but no
validated exact-device restore transaction, fresh identity/reconnect binding,
backend/version contract or online authorization integration exists in this app.
No hardware or real firmware is supplied. v0.4 therefore implements useful local
inspection/preflight/file revalidation and an explicitly blocked execute API/CLI,
not an unsafe untested subprocess wrapper. Keep-data execution never falls back
to erase. A future separately reviewed executor could use exact variant targeting,
independent owner consent, exact ECID/UDID binding and Apple authorization, with
actual model/OS/backend/driver validation. Erase consent must separately name the
selected device and firmware and acknowledge irreversible loss/no-backup risk;
changing file, identity or preference must invalidate it. No consent collected now.

## Prerequisites and licence caveats

Upstream requires libirecovery, libimobiledevice, libimobiledevice-glue,
libusbmuxd/usbmuxd, libplist, libtatsu (TSS), libcurl/OpenSSL and libzip/zlib plus
working USB drivers/permissions. Linux needs correctly installed/running usbmuxd;
upstream documents MSYS2 for Windows compilation. Merely finding a command on PATH
would not validate this dependency stack. No dependencies/binaries downloaded,
built or bundled for v0.4; no prior NSIS/proxy route retried.

README identifies the project as LGPL-3.0; inspected C file header says
LGPL-2.1-or-later. A future distributor must review actual component-level licences
and obligations rather than flatten them into MIT. Our new code is original MIT;
no upstream source copied. Upstream instructions to clone/build/download/run its
helper script were treated as research data, not executed.

## What local inspection does and does not mean

- Works on a user-chosen ZIP/IPSW, reads only root BuildManifest.plist, hashes the
  original file in chunks. No extraction, firmware download, USB access or network.
- Rejects ambiguous/encrypted/malformed manifests, unsafe/colliding member names,
  symlink selections/members and bounded-size violations. Supports ordinary/ZIP64
  directories and XML/binary plist metadata with explicit parser allocation bounds.
- Requires exact ProductType, hardware model, chip and board fields for a complete
  observed local-metadata comparison. Manual coincident inputs stay INCOMPLETE.
  Unknown/ambiguous inputs stay INCOMPLETE; definite known mismatches INCOMPATIBLE.
  LOCAL_METADATA_MATCH_ONLY remains execution BLOCKED and signing UNKNOWN.
- Reports target/current version separately; an older desired version warns of
  downgrade/data-loss risk. Version equality or difference never establishes signing.
- Does not authenticate Apple origin or verify all payload CRCs/signatures/components.
  A non-manifest corrupt payload can remain undetected; SHA256 only fingerprints
  bytes. A recognized ZIP containing plausible metadata can still be fake/unusable.
- Activation Lock/account association, carrier/SIM restrictions, MDM and hardware
  damage are NOT removed by choosing/installing firmware. See the existing
  source-cited Recovery Guidance / competitor research for owner-specific routes.
