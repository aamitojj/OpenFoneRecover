# v0.6 current addendum

Optional real signed ERASE execution now lives in `restore.py`: see
[RESTORE-v0.6.md](RESTORE-v0.6.md) for the full current safety/research contract.
It requires modern external tools, fresh observed ECID/board/chip identity, full
file revalidation and separate typed loss consent. Keep-data execution remains
disabled; no physical restore was tested. GUI and CLI share the guarded executor;
active native process is never automatically killed on timeout/close/cancel.
The older notes below describe the earlier read-only/preflight implementation,
not the complete v0.6 execution capability.

# Architecture and device registry strategy

## Current data flow

CLI / threaded optional Qt -> Backup -> plist metadata + SQLite read-only inventory ->
strict validation -> existing hashed regular payload -> NEW output directory + receipt.
No outbound network is needed. No UI dependency is imported on core CLI paths.

`devices.discover` is a narrow subprocess adapter (argument array, shell=False,
bounded timeouts). It executes user-installed `idevice_id -l` and `ideviceinfo -u ID -s -x`; simple connections avoid auto-pairing. Windows adds a fixed read-only PowerShell PnP query with present USB VID_05AC filtering. No hidden
pairing, recovery-mode entry, restore or install behavior. `DiagnosticsProvider` is a
future protocol and `RepairRequirements` is a requirements record, not a fake service.

## Snapshot and export model

A supported backup contains boolean IsEncrypted=false in Manifest.plist and a valid
Manifest.db Files table. Optional Info/Status plists expose device/snapshot metadata;
unknown snapshot state is reported, not converted into a success guarantee. Active
SQLite sidecars are rejected. Source DB is read-only/immutable: operators must provide
a stable completed backup copy, not one being updated by Finder/another process.
The core validates metadata before export and rechecks regular payload files. Output
is generated hash names plus mapping, avoiding traversal, name collisions, Unicode
normalization and Windows reserved-name attacks from backup filenames. Source content
and modification times are asserted unchanged in tests; access-time preservation is
not promised. Arbitrary concurrent host mutation is outside the threat model.

Limitations: all inventory rows load into RAM; quick_check/inventory/export run in a worker for the GUI; model/filter operations remain on the UI thread;
no Python object unpickling, keyed-archive metadata interpretation or semantic content
parser. No automatic source repair and no output merge/overwrite. Copy errors can
leave partial output; no success receipt is written until all selected copies finish.
A receipt is not an atomicity guarantee after power loss; production needs fsync,
transactional completion markers, progress/cancel and export size planning.

## Device registry: do not pretend a static name table is compatibility

Current source trusts no model allowlist: it displays backup Product Type verbatim
and never turns a friendly-name lookup into a restore permission. Synthetic fixtures
use Synthetic1,1, not a fake real-model support assertion.

Future registry fields: product_type, hardware_model/board_config, chip_id, board_id,
friendly_name, provenance_url, source_revision, license, observed_iOS/build and
verification_date. Keep identity separate from per-feature capability and USB mode.
Unknown devices remain visible as unknown rather than guessed. Avoid serial/UDID
collection unless needed, keep it local, redact logs.

Candidates: libirecovery's versioned device mapping for hardware identifiers (after
license/source-table audit); user-owned Backup Info.plist/Lockdown metadata for observed
identity; Apple firmware manifests and live authorization for restore compatibility.
Do not scrape a random spec site, silently auto-update executable mappings, claim all
models from a name table, or infer current signing from a cached model database.
This release imports no upstream table. A future adapter must pin its data revision,
preserve licenses, handle new identifiers gracefully and test model/build mismatch.

## v0.2 workers and Windows bundle

One QThread job at a time, queued UI signals, retained worker lifetime until finished,
cooperative Event cancellation and close-waits rather than terminate. SQLite
connections are created/closed inside worker operations; none is shared across threads.
Cancellation can leave partial new exports and never writes a success receipt for
a cancelled operation. Large inventories still need pagination/resource hardening.

Windows distribution uses official embeddable CPython plus a minimal dynamic
Core/Gui/Widgets/qwindows subset. Explicit _pth paths ignore user PYTHONPATH/site
customizations. Source and licence archives accompany it. Native PE/hash checks are
not runtime verification; Wine Qt load failed. NSIS installer source exists but
compiler installation was blocked by normal package-download HTTP 500 failures.
No compiled installer is claimed. See WINDOWS.md and SOURCE-ACCESS.md.

## v0.3 explicit observation vs conditional planning

`recovery_info.query_recovery` invokes only installed `irecovery -q` on explicit
operator request, in the existing worker. It preserves recovery/DFU/Port DFU/WTF
labels, rejects malformed/duplicate/oversized known fields, drops sensitive extras
and keeps product registry provenance separate from ECID/hardware board identity.
No iOS version or lock status is inferred. Failed access is not proof of no phone.

`planner.build_plan` is a pure local function with explicit condition/ownership/
backup/activation/priority context. It has no subprocess, device handle or network
API, never receives detected-device state, and produces no actionable device command.
GUI planning is instant and independent of worker IO; query results never select a
lock condition automatically. Official manual routes are labelled as guidance.

## v0.4 Device Recovery

`firmware.py`: bounded local ZIP/ZIP64/XML/binary plist inspection, original file
streaming hash, frozen FirmwareReport/BuildIdentity/DeviceIdentity/PreparedRecovery.
Pure local comparison separates manual vs observed inputs; signing is never
inferred. Recheck rehashes; execution always fails closed, no backend runner.
`firmware_gui.py`: optional view delegated to shared safe worker, explicit
preferences, revision-token invalidation and redacted identifier summaries.
`firmware_fixture.py`: deterministic synthetic metadata only, never bootable.
No app network paths or device-changing flags added. See FIRMWARE-SAFETY.md.

## v0.5 no-backup/device-information shell

`no_backup.py` composes only read-only discovery and optional recovery query.
Their observations remain separate; no multiple-target association is inferred.
`device_details.py` minimizes returned metadata: reviewed primitive fields shown,
sensitive keys redacted, arbitrary unknown/complex fields withheld rather than
accidentally disclosing secrets. Missing fields remain unknown, never invented.
`no_backup_gui.py` is the prominent six-tab dashboard with one-click async scan,
human summaries, data preference and source-cited no-backup guidance. It can
transfer preference/no-backup context into local firmware preflight, never execute.
Tactile gradient/border buttons have pressed and keyboard-focus states.

Windows distribution is a real-runner PyInstaller onedir / Inno Setup pipeline.
DLLs remain replaceable and corresponding sources/licences are bundled. Initial
real Windows failures drove explicit SQLite URI and Windows timestamp/path-alias
fixes; exact current CI evidence is in the versioned validation/run artifacts.

## v0.7
activation.py provides exact read-only observations, separate single-use Apple-data consent and actual fixed batch process + status readback. downgrade.py wraps existing real restore transaction with bound version provenance/intent; runtime.py resolves vetted bundled tools. jailbreak.py is an offline partial conservative matrix only. services_gui.py exposes async diagnostics/retry/checker with no arbitrary shell. Native source recipe/TLS profile and separate workflow provide provenance; no device operation in tests/CI.

## v0.8
v0.8 normal_recovery.py preserves original erase executor: expiring combined normal-entry/erase binding, fresh normal read, bounded same-ECID recovery wait then independent erase checks. FirmwareView automates read-only preparation, never execution. Home/sidebar routes existing pages; optional advanced details.
