# Competitor / open-source comparison — 7 November 2026 (IST)

## Evidence standard and scope

Bounded pass: three targeted web searches; a small set of primary vendor FAQs,
feature/compatibility pages, Apple support pages, three upstream source/README reads,
licence read and one three-result GitHub issue search. No vendor binary downloaded,
installed or executed; no phone connected; no proprietary UI/code copied. Executable
versions and claimed success rates were not verified. These are page snapshots on
this date, not a maintained compatibility database or our own hands-on findings.

There ARE genuine device-specific techniques and real restore tools. It would be
wrong to equate all such tools with fraud, or to infer that one technique handles
all chips, iOS versions, lock states and future updates. Conversely a vendor's “all
models” headline is not a verified per-feature model/build matrix. Screen-passcode
reset, local-account changes, Activation Lock/server ownership, carrier eligibility,
SIM PIN, organization enrollment and hardware failure are different problems.

## Commercial examples: vendor claims, NOT capabilities we tested

| Product / primary page | What its own documentation says | Boundaries and what it does NOT establish |
|---|---|---|
| Tenorshare 4uKey [activation compatibility table](https://www.tenorshare.com/supported-ios-devices-to-bypass-activation-lock.html) | Advertises grouped support: iOS 26.0–26.1 with iPhone 11 through 17-series group; iOS 18.0–18.7.2 with XR/XS through 16-series group; separate older-device rows for 12.0–14.8.1 and 15.0–16.7.10. Page names Windows/Mac. | Grouped lists are not proof every model runs every build in its row. No tested executable version, chip-by-chip matrix, permanent server-side removal, cellular survival or restart/update survival established here. Modern coverage claims must be independently checked, not assumed impossible or accepted as fact. A live search excerpt of the vendor product page separately said screen/activation operations erase data; no proprietary test performed. |
| Tenorshare ReiBoot [FAQ](https://www.tenorshare.com/faq/reiboot-for-ios.html) | Claims Standard Repair preserves data, Deep Repair and factory reset erase. FAQ limits downgrade to beta → latest official iOS, not arbitrary historical versions. Says data-preserving repair needs unlocked device and >800 MB device space; hardware faults are outside software repair. | “No data loss” is a vendor claim with prerequisites, not a guarantee. Enter/exit recovery changes device state; neither implies a lock is removed. FAQ gives no precise current executable/device-build coverage matrix. It also suggests disabling antivirus: that advice was NOT followed and is NOT recommended by this project. |
| iMyFone LockWiper [FAQ](https://www.imyfone.com/support/imyfone-lockwiper/) | Screen passcode unlock erases. Claims different behavior for Screen Time/MDM; its Apple ID no-data-loss example is iOS 10.2–11.4 with Find My enabled. Says local Apple ID removal is NOT deletion from Apple servers and warns that erase/update/iTunes restore can undo it. Lost/stolen/Activation Lock is not equated with that local account mode; vendor points to a separate product. | Strong evidence that “remove Apple ID” and permanent Activation Lock release are not interchangeable. FAQ calls for feature-specific trial compatibility checks on PC/Mac; no current per-chip/patch/host-OS matrix or hands-on success established. A claim to skip MDM is not proof of release from organization enrollment. |
| iMyFone Fixppo [FAQ](https://www.imyfone.com/support/imyfone-fixppo/) | Claims Standard Mode and enter/exit recovery preserve data; Advanced Mode/Reset erase. Requires DFU/recovery for its repair workflow and 8–10 GB host space to extract firmware. PC/Mac feature-specific compatibility checking rather than a complete matrix on this page. | Firmware/software repair is not a hardware fix or Activation Lock/carrier unlock. “Standard” vs “Advanced” labels are product-specific, not standardized technical guarantees. We did not validate current model/iOS/OS coverage or no-data-loss claims. |
| iMobie AnyUnlock [activation page](https://www.imobie.com/anyunlock/icloud-activation-unlocker.htm) | Advertises iPhone 5s–17 family lists, iOS 12–26.1, Windows 7/8/8.1/10/11 and macOS 10.11+. Says a small older-device subset may require jailbreak. | The SAME page warns calls/cellular data/FaceTime/iMessage/iCloud Settings sign-in/iTunes may be unavailable and reset/update/firmware flash/restart may relock. That contradicts an unqualified reading of its “enjoy all Apple services” headline. These are vendor statements, not proof of permanence or full offline/cellular usability. Exact supported pairings remain unverified. |

Vendor URLs are live primary evidence for their statements, not endorsements. Some
pages have no software release/build date; do not silently turn the retrieval date
into a product-version assertion. No pricing, ratings or success statistics adopted.

## Independent / issue evidence and its limits

[RottenWiFi AnyUnlock analysis](https://rottenwifi.com/imobie-anyunlock-review-features-limits-pricing-and-real-world-evidence/),
published 6 September 2026, was read. It explicitly states that it is based on
documentation and user reports, NOT a documented hands-on test; it also contains
commercial product links. It distinguishes local setup/profile changes from server
ownership and notes feature-specific iOS intervals. Those intervals are secondary
claims, not merged with the vendor's broad range into a fabricated support matrix.
No independent reproducible model-by-model bypass benchmark was established.

Public upstream issue evidence (anecdotes, not universal/current failure rates):

- [libirecovery #41](https://github.com/libimobiledevice/libirecovery/issues/41),
  28 August 2018: reporter describes an iPhone 5s failing with Windows Update Apple
  driver 423.36.0.0 while iTunes works. Historical evidence that driver/tool recognition
  can differ; not a claim that present drivers are broken. No proposed code patch used.
- [libirecovery #144](https://github.com/libimobiledevice/libirecovery/issues/144),
  22 September 2025: reporter says macOS 26 Finder capture prevents DFU USB open.
  Shows “present” need not mean accessible. Report not independently reproduced.
- Third search hit [#29](https://github.com/libimobiledevice/libirecovery/issues/29),
  16 February 2017, reports a libusb endpoint issue. Again historical, not current
  tested diagnosis. Do not automatically recommend driver replacement or security changes.

## Genuine open-source projects: precise scope, not universal unlocking

1. **libirecovery**, inspected revision `3301fe7d834a485b368cd7edf20f7535d6d598b4`:
   [query source](https://github.com/libimobiledevice/libirecovery/blob/3301fe7d834a485b368cd7edf20f7535d6d598b4/tools/irecovery.c).
   `-q` selects query-info and prints MODE/CPID/BDID/ECID and, when its registry maps
   the device, PRODUCT/MODEL/NAME. Recovery, DFU, Port DFU and WTF are distinct labels.
   Upstream includes state-changing operations too; our adapter invokes ONLY `-q`.
   LGPL-2.1; no source copied or binary bundled. Installed version may use stale
   model mappings; query absence/error does not establish lock state. Windows depends
   on working compatible driver/USB access. One attached recovery target per query;
   no multi-device association claim or installed-iOS detection is made.
2. **idevicerestore**, revision `ae8cfb4aa919000b283a0fe7db96b1a321a010d3`:
   [README](https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/README.md).
   A real cross-platform firmware restore implementation; LGPL-3.0. README warns it
   can irreversibly destroy data. Crucially, even its default update restore can
   become an erase restore if firmware lacks a Customer Upgrade Install variant.
   Therefore we do not wrap “default update” as guaranteed non-erasing repair. No
   restore integration or command execution in this release. Signing/authorization,
   model/build compatibility, restore-variant preflight and actual hardware testing
   would be mandatory future gates; exploit/custom-firmware paths are not adopted.
3. **palera1n**, revision `3ba32c40dbd90b9bcff1a71b5f9ee26c3388b0ad`:
   [README](https://github.com/palera1n/palera1n/blob/3ba32c40dbd90b9bcff1a71b5f9ee26c3388b0ad/README.md),
   [licence](https://github.com/palera1n/palera1n/blob/3ba32c40dbd90b9bcff1a71b5f9ee26c3388b0ad/LICENSE).
   Genuine device-specific jailbreak project, not universal Activation Lock/account
   removal. README limits its scope to A8–A11/T2 and supported OS families, lists
   older iPhones (6s through X), and requires Linux/macOS host; A11/iOS16 has reset/
   passcode restrictions and USB/CPU/VM constraints. These demonstrate concrete
   hardware/OS boundaries, not instructions or integration proposals. Main project
   licence is MIT; embedded components require their own review. No jailbreak binary,
   exploit implementation, passcode-disabling procedure or bypass walkthrough is
   shipped, run or recommended here. Future compatible-device research would still
   require explicit authorization and separate security/legal/hardware review.

Previous upstream research on libimobiledevice/pymobiledevice3/encrypted backup
readers remains in RESEARCH.md. Being open source or exposing USB protocols does
not by itself make protected data decryptable or account/carrier restrictions removable.

## Apple primary baseline and conditions implemented in the planner

- [Recovery update/restore](https://support.apple.com/en-us/118106), published
  12 August 2026: try Update if not already tried; Restore reinstalls iOS and erases
  data; persistent failure/damaged buttons may require service. Our app runs neither.
- [SIM PIN / PUK](https://support.apple.com/en-us/118228), 14 January 2026:
  never guess; carrier supplies the appropriate code or replacement; wrong attempts
  can permanently lock SIM/eSIM. Distinct from carrier network unlocking.
- [Activation Lock removal](https://support.apple.com/en-us/108934), 15 October 2026:
  applicable owner credentials/device passcode, owner web removal or eligible Apple
  proof-of-purchase assistance; organizational devices go to IT. This is not an app
  bypass capability, and erasing alone does not clear the account link.
- Earlier primary references retained: [forgotten passcode](https://support.apple.com/en-us/118430),
  [carrier authorization](https://support.apple.com/en-us/109316),
  [activation security](https://support.apple.com/en-us/108794),
  [signed software authorization](https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web).

## What inspired v0.3, and what did NOT

Useful verified ideas: separate modes/features; expose prerequisites; report query
metadata with provenance; distinguish USB absence from access/driver failure; ask the
visible symptom; show preservation/erase/activation risks BEFORE a proposed operation.
Implemented original planner and read-only optional query adapter, not commercial
unlock algorithms. Every plan labels itself conditional manual guidance, requires
ownership context, includes sources, and reports no verified lock or performed action.

No universal “everything” promise, carrier/MDM/Activation Lock circumvention, passcode
cracking, active restore/erase/flash, firmware download or hardware repair. No secrets
collected. Advertising, vendor-hosted testimonials and documentation reviews do not
upgrade those features to implemented/tested status.

Research navigation caveats: one guessed Fixppo support URL returned 404; its actual
FAQ above was subsequently located via search. An old iMobie FAQ URL returned generic
sales content; it was not used as technical compatibility evidence. No failed compiler/
proxy network route from the Windows packaging work was retried.
