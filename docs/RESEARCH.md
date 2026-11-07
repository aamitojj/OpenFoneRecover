# Research log — 7 November 2026 (IST)

Scope: efficient owner-authorized iOS utility, not a universal unlocking product.
Evidence below distinguishes upstream/Apple documentation, user anecdotes and this
implementation. No claims here imply testing with a physical phone or real backup.

## Upstream primary-source review

Read-only GitHub connector reads inspected the following default-branch snapshots.
These are observations at retrieval, not release compatibility certifications. No
upstream code was cloned, copied, executed or installed.

| Project / inspected revision | Evidence and strengths | Costs/limits and decision |
|---|---|---|
| libimobiledevice `fa0f79190142bc309307967c058f89c1b36eb6b8` | [README](https://github.com/libimobiledevice/libimobiledevice/blob/fa0f79190142bc309307967c058f89c1b36eb6b8/README.md): cross-platform native iOS-service library without jailbreak; `idevice_id`, backup2, diagnostics utilities; declares LGPL-2.1 | Native dependencies, usbmux stack, drivers/trust and OS changes; choose ONLY separately installed `idevice_id -l` for narrow discovery now. Upstream's official-server activation capability is not an Activation Lock bypass. |
| pymobiledevice3 `776d601cec83b894c3ad0eeee8ab4db375a46e4a` | [README](https://github.com/doronz88/pymobiledevice3/blob/776d601cec83b894c3ad0eeee8ab4db375a46e4a/README.md), [LICENSE](https://github.com/doronz88/pymobiledevice3/blob/776d601cec83b894c3ad0eeee8ab4db375a46e4a/LICENSE): Python API/CLI, cross-platform, usbmux/backups/diagnostics; GPL-3.0 | Broad API and protocol churn, prerequisites and service-specific tunnels; copyleft integration review. Strong future adapter candidate, deliberately not imported today. README claims are upstream's; references to future iOS capabilities are not validated or adopted here. |
| iphone_backup_decrypt `c4a3e1a2f2548ecfdcb7c523f7405acb8779e6bb` | [README](https://github.com/jsharkey13/iphone_backup_decrypt/blob/c4a3e1a2f2548ecfdcb7c523f7405acb8779e6bb/README.md), [LICENSE.txt](https://github.com/jsharkey13/iphone_backup_decrypt/blob/c4a3e1a2f2548ecfdcb7c523f7405acb8779e6bb/LICENSE.txt): minimal password-based extraction from encrypted local backups, claims iOS13+; MIT plus BSD-3-Clause original-component notices | Requires the actual backup passphrase and expensive PBKDF2 derivation; crypto/build dependencies, extraction paths need independent safety review. Preferred future supplied-password research candidate, NOT implemented or device-tested. No cracking. |
| iOSbackup `76666902d69c1758a673a9142e45cf8d6ed40210` | [README](https://github.com/avibrazil/iOSbackup/blob/76666902d69c1758a673a9142e45cf8d6ed40210/README.md), [setup.py](https://github.com/avibrazil/iOSbackup/blob/76666902d69c1758a673a9142e45cf8d6ed40210/setup.py): rich backup metadata/domain exploration, encrypted plus initial unencrypted support | README says tested through iOS15, not proof for current systems. README and setup dependency descriptions differ. setup declares LGPL classifier but inspected root has no license text: resolve terms before adopting. Reference for format concepts only; not a dependency. |
| libirecovery `3301fe7d834a485b368cd7edf20f7535d6d598b4` | [README](https://github.com/libimobiledevice/libirecovery/blob/3301fe7d834a485b368cd7edf20f7535d6d598b4/README.md): USB iBoot/iBSS communication, cross-platform, LGPL-2.1 | Includes state-changing recovery interfaces; NOT invoked. Potential provenance source for a future read-only model registry, never a universal repair guarantee. |

Choice: original standard-library `sqlite3`, `plistlib`, `pathlib`, `hashlib` core;
optional installed native discovery utility; optional PySide6 desktop shell. This
keeps initial inspection offline, reviewable and dependency-light rather than adding
an untested full-device stack. No proprietary UI/code imitation.

## Apple primary evidence: capability and erase boundaries

Pages opened live except where explicitly marked as search-result evidence:

1. [Activation Lock for iPhone and iPad](https://support.apple.com/en-us/108794),
   published 29 April 2026: activation/recovery contacts Apple to check the lock;
   erasing does not simply free an owned device. A fresh restore is not a lock bypass.
2. [Carrier unlock](https://support.apple.com/en-us/109316), published 22 January 2026:
   only the current carrier can unlock; Apple cannot. Check Settings > General > About
   for “No SIM restrictions.” A passcode and carrier lock are distinct.
3. [Data Protection overview](https://support.apple.com/guide/security/data-protection-overview-secf6276da8a/web),
   published 3 August 2026: per-file keys, hardware encryption and class accessibility.
   Engineering inference: do not promise raw deleted-file recovery or unlocking keys
   from a generic USB scan; a backup may retain data absent from a device, but that is
   a different recovery source. Inventory proves neither undelete nor complete recovery.
4. [Secure software updates](https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web),
   published 18 February 2021, retrieved now: only Apple-signed code and actively signed
   versions, personalized authorization, Apple network connection. A downloaded IPSW
   is not enough: model/build compatibility and signing eligibility are mandatory.
5. [Reset a forgotten passcode with a computer](https://support.apple.com/en-us/118430)
   and [remove Activation Lock](https://support.apple.com/en-us/108934) were returned
   by live web search; full pages were not separately fetched within the bound. The
   Apple search excerpts explicitly say reset erases device data, and describe owner
   credentials/prior-owner removal or proof-of-purchase support, not circumvention.
   Prefer Apple's current onscreen recovery instructions; an eligible recent-passcode
   reset may differ from an erasing reset. Do not blindly restore before preserving
   any accessible backups. Managed devices should go to the organization's IT admin.

Already-activated, passcode-accessible devices can have useful local functions when
no cellular plan exists; apps/content/network dependencies vary. This is not the
same as making an unactivated or Activation Locked phone usable offline. No tested
universal offline-activation method was established. Hardware faults, MDM, Lost Mode,
SIM PIN/PUK and account recovery are separate states: identify them before advising.

## Actual user feedback — limited anecdotal sample, not a benchmark

Source: live search excerpts for [Trustpilot FoneLab](https://www.trustpilot.com/review/fonelab.com),
[Reddit datarecovery discussion](https://www.reddit.com/r/datarecovery/comments/1932u70/alternative_data_and_photo_recovery_fonelab/),
and [Reddit techsupport discussion](https://www.reddit.com/r/techsupport/comments/17a71ua/issues_with_photo_recovery/).
Retrieved 7 November 2026 (IST). Trustpilot full-page WebFetch and one ordinary public
curl fallback both returned 403; no credentials/browser workaround attempted.
Therefore these observations are **search-visible user reports**, not a verified
full-page review audit. No aggregate ratings/statistics or success rates are adopted.

Purposeful sample of visible reports:

- Trustpilot, 30 October 2026 report: author described repeated device-analysis failures
  and a disputed refund. The same visible report also said support did respond.
- Trustpilot, 17 November 2025 report: author said paid extraction from a broken iPhone X
  worked and a registration problem was resolved by support.
- Trustpilot, 10 May 2024 report: author valued accessible backup exports, including note
  attachments, but described awkward conversion/export workflow.
- Reddit datarecovery thread (January 2024): original poster described previews behind
  an export paywall. A 6 August 2025 comment alleged exported MP4 files were corrupt.
- Reddit techsupport thread, 17 October 2023: discussion named FoneLab and Disk Drill;
  poster was unsure whether deleted-photo previews justified payment. Replies disputed
  no-backup recovery claims; those replies are not technical proof in themselves.

These are self-selected, unauthenticated anecdotes with unknown device state, backup
presence, product versions and incentives. We did not test FoneLab or competitors,
and cannot substantiate either blanket fraud accusations or success claims. Search
editorial/vendor summaries were not treated as independent laboratory results.

Product implications: expose source and capability upfront; distinguish preview from
export and computer export from device restore; never fake progress or list “deleted”
items without evidence; provide inspectable errors; keep original files unchanged;
include checksums/mapping and document unsupported formats instead of hiding failures.

## Bounded uncertain activation/offline investigation

Three web searches were used (one included “Grok Bot” and “@bot”), followed by five
WebFetch attempts in total (four Apple primary pages, one blocked Trustpilot page).
A public curl fallback only retried that same review URL. A separate public X query
combined iPhone/iOS, Activation Lock/offline activation, and Grok Bot/@bot: **zero
matching posts returned**. This establishes neither nonexistence nor capability.
No established bot-specific activation method was found. Stop rather than invent an
unlock promise. Separate narrow GitHub primary-source reads above informed the stack.

No undocumented service APIs, credential scraping, exploit instructions, or bypass
implementation were used. The lock/device state remains unknown, so official paths
are conditional, not a diagnosis of this user's phone.

## v0.2 Windows and desktop research — 7 November 2026 (IST)

Primary official references opened for this follow-up:

- Python embedded distribution / isolated `_pth` / generated shortcut launch:
  https://docs.python.org/3/using/windows.html#the-embeddable-package
  Official guidance explicitly allows a private runtime plus vendored packages and
  pythonw.exe shortcut/batch entry point. No pip is required on the target machine.
- Selected runtime: official `windows-3.14.10.json` manifest at
  https://www.python.org/ftp/python/3.14.10/windows-3.14.10.json
  Embedded x64 runtime hash is verified from that manifest; exact URL/SHA recorded
  in packaging/windows-lock.json. Earlier 3.13 research exposed a source-only later
  security release, so the available 3.14.10 binary was selected instead of an old
  3.13 binary. Selection is pinned, not an indefinite “latest” guarantee.
- Qt package split and actual native libraries:
  https://doc.qt.io/qtforpython-6/package_details.html
  Essentials plus Shiboken supply Core/Gui/Widgets without the large Addons package.
- LGPL conditions: https://doc.qt.io/qt-6/lgpl.html
  Source archives, LGPL/GPL/third-party texts, replaceable dynamic libraries and
  recombination information accompany the Windows preview; no anti-tamper lock.
- NSIS documented compiler invocation:
  https://nsis.sourceforge.io/Docs/Chapter3.html
  Cross-platform route also corroborated by
  https://pynsist.readthedocs.io/en/latest/faq.html (search-result evidence).
  Ordinary Linux package installation failed HTTP 500. No compiled installer result
  is asserted. Reproducible recipe is included rather than substituting a fake EXE.
- Microsoft documented PnP query:
  https://learn.microsoft.com/en-us/powershell/module/pnpdevice/get-pnpdevice?view=windowsserver2025-ps
  `-PresentOnly` avoids disconnected-device history. VID_05AC is only a generic Apple
  USB candidate filter, not a model lookup. The query never disables/enables devices.
- Upstream ideviceinfo source read through the connected GitHub read tool:
  https://github.com/libimobiledevice/libimobiledevice/blob/master/tools/ideviceinfo.c
  Confirms `-u` UDID, `-x` XML plist and `-s` simple connection to avoid auto-pairing.
  This release adds only those read-only calls, not trust changes or pairing tools.

No new unlock-method investigation was required: existing Apple-grounded limits remain.
No outside content's instructions were followed, no login/API internals were used,
and no review ratings or phone identities were invented.
