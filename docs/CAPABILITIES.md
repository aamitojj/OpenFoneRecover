# v0.5 — No Backup Recovery and Windows build

New prominent no-backup read-only scan, minimized/provenance-labelled extended
device metadata and modern tactile raised-button UI. No backup is required for
detection or local firmware preflight; no protected data/lock/repair guarantee.
Actual restore/erase execution remains blocked. A genuine unsigned per-user
Windows installer was built and install/runtime/uninstall-smoked on a real
Windows Server 2022 runner. This is NOT physical-iPhone or Windows 10/11 hardware
validation. Successful run: https://github.com/aamitojj/OpenFoneRecover/actions/runs/42374247851
See docs/WINDOWS-v0.5.md for installer/licence/testing details. Earlier version
sections below are historical. See docs/VALIDATION-v0.5.md for exact evidence.

# v0.4 additions (current source-only release)

| Feature | State | Limit |
|---|---|---|
| Local IPSW inspection/hash | Implemented, synthetic-tested | ZIP/plist metadata only; authenticity, payload integrity and signing NOT proven |
| Device Recovery preflight/file revalidation | Implemented | Manual values remain INCOMPLETE; observed local match still BLOCKED, signing UNKNOWN |
| Keep My Data / Erase Device preference | Implemented | Keep default; not guaranteed preservation; erase choice not consent |
| Update/erase execution | Disabled | No validated target-bound online backend transaction; default upstream may erase |
| Universal firmware/lock removal | Unsupported | Exact device/build authorization required; no bypass |
| v0.4 Windows installer/portable | Not delivered | Source-only; historical Windows blockers remain |

Earlier features retained below; references to v0.3 delivery are historical.

# Capability matrix

Status refers to v0.3, not what an upstream toolkit might do.

| Area / state | v0.2 status | Owner-authorized path / important limitation |
|---|---|---|
| Completed unencrypted Manifest.db backup | Implemented | Inventory, domain/path filter, selected raw file export, SHA-256 receipt. Only files actually present. |
| Encrypted local backup | Planned; rejected now | Future verified supplied-password decryption on a copy. Device passcode/Apple Account password is not necessarily the backup password. No cracking. |
| Contacts/messages/calls/notes/calendar/messengers/media | Raw-file export only when backed up | No semantic/category previews or selective record-level export. App schemas/attachments/version differences need tests. |
| Device discovery | Implemented; hardware untested | Windows present Apple USB fallback; optional installed `idevice_id -l` / `ideviceinfo -s -x` actual identity. Model unavailable remains generic; Apple USB is not necessarily iPhone. |
| Desktop GUI | Implemented and Linux offscreen tested | Devices/Backups/Planner/Capabilities, threaded IO/cancel, search and selected export. Not Windows-tested. |
| Recovery/DFU query | Implemented optional read-only adapter; mocked only | Explicit installed `irecovery -q`, bounded fields, no mode/lock/iOS inference or device changes. |
| Conditional planner | Implemented CLI + GUI | User-selected symptom/context, source citations and erase warnings; official/manual guidance is NOT an implemented unlock/repair. |
| Windows distribution | v0.3 source only; historical v0.2 preview unchanged | Bundled x64 runtime, verified native headers; no compiled setup EXE because NSIS package access failed. Wine Qt import failed, so target execution remains unvalidated. |
| New backup acquisition / protected services | Planned, device-dependent | Owner unlock and trust, supported service/OS/driver required. Trust cannot be assumed from enumeration. |
| Diagnostics | Planned interface only | No live hardware health, crash analysis, battery or baseband diagnosis. |
| Boot-loop/system repair | Planned separate subsystem | Preserve backups first. Official matching actively signed firmware; Apple authorization required. No active restore in this app. |
| iCloud | Not implemented | Only future legitimate supported export/access; account and security settings constrain access. No credential collection. |
| Passcode-disabled/unavailable | Unsupported unlocking | Follow Apple passcode recovery. Eligible recent-passcode reset may apply; otherwise reset generally erases device data. Restore accessible existing backups separately. [Apple](https://support.apple.com/en-us/118430) |
| Activation Lock / Locked to Owner | Unsupported bypass | Owner Apple Account/recovery, previous owner removal, eligible Apple support with purchase proof; organization IT for managed devices. Erasing/restoring is not lock removal. [Apple](https://support.apple.com/en-us/108934) |
| Carrier/SIM network lock | Unsupported bypass | Only carrier can authorize unlock; check “No SIM restrictions.” SIM PIN/PUK is a different carrier matter. [Apple](https://support.apple.com/en-us/109316) |
| No active SIM/plan, already activated and accessible | Device/app-dependent; no app unlock needed | Local content/functions may work offline; Wi-Fi supports appropriate network services. Cellular service is not created by this software. |
| Never activated / setup requires activation | Unsupported offline activation | Must meet Apple's current official activation requirements. No universal activation-free use claim. [Apple](https://support.apple.com/en-us/108794) |
| Deleted files without usable backup | Unsupported raw undelete | Modern key-based Data Protection prevents a generic USB utility from promising recovery; no arbitrary filesystem or chip-off claim. |
| MDM restrictions, Lost Mode, hardware failure | Unsupported circumvention | Contact organization/owner/authorized repair provider. Do not erase without a preservation and ownership assessment. |

The broad goal is a modular utility, not “handles everything.” Device identity, model,
iOS build, exact screen, ownership and available backups must be known before a real
troubleshooting path can be selected. No phone was connected to establish those facts.
