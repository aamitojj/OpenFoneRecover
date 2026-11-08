# v0.6 current addendum

Optional real signed ERASE execution now lives in `restore.py`: see
[RESTORE-v0.6.md](RESTORE-v0.6.md) for the full current safety/research contract.
It requires modern external tools, fresh observed ECID/board/chip identity, full
file revalidation and separate typed loss consent. Keep-data execution remains
disabled; no physical restore was tested. GUI and CLI share the guarded executor;
active native process is never automatically killed on timeout/close/cancel.
The older notes below describe the earlier read-only/preflight implementation,
not the complete v0.6 execution capability.

# v0.4 Device Recovery safety contract

No device-changing code path is implemented. `execute_recovery()` and the explicit
`recovery-execute` CLI always error BLOCKED; no runner is called. GUI has no active
restore/erase button. Inspect/prepare/recheck are meaningful local operations, not
successful repair simulations. Keep My Data is the default preference, not a
promise; Erase Device is a preference, NOT execution consent.

## Limits / hostile local files

Before constructing ZipFile, bound central directory <=32 MiB and members <=20,000
using the EOCD/ZIP64 metadata; reject multi-disk/ambiguous/trailing formats. Limit
BuildManifest <=16 MiB uncompressed, identities <=512, products <=512. Metadata
compression is stored/deflated only. Reject encrypted members, duplicate or
case-colliding names, non-root/case aliases of BuildManifest, traversal/drive paths
and symlink members/selections. No member is extracted. Real archives outside
these conservative limits may be unsupported rather than corrupt.

XML is pre-parsed with depth<=64, nodes<=200,000, no internal DTD/entity expansion;
standard Apple external DOCTYPE is permitted but never fetched. Binary plist
object tables/offsets/object spans and <=500,000 references are bounded before
stdlib allocation. Duplicate dictionary keys are rejected. Metadata fields are
validated and minimized before presentation. This is not a formal security audit
or cryptographic authentication; use trusted firmware from supported channels.

Streaming SHA256 uses 1 MiB chunks and cooperative cancellation; no whole-file
read/testzip/payload decompression. Compare file size, mtime/ctime/device/inode
before/after the same open handle and pathname; fail if changed. This does not
establish a race-free future restore transaction. `validate_prepared` rereads
metadata AND hash and compares the entire frozen report. Its result means only
unchanged at that check, not authorization to execute or a fresh device check.

## Target / consent binding

Frozen PreparedRecovery includes frozen file report, target snapshot, preference,
backup context and selected identity index (when unambiguous). CLI manual values
are always marked user-entered. GUI observed targets originate from existing
read-only discovery/query adapters; generic PnP candidates do not supply exact
identity. Recovery query registry fields remain version-dependent claims.

Manual and observed values are not silently merged. Changing target, file,
preference, manual field or backup invalidates the plan; refreshing observations
clears stale targets first. A revision token drops stale worker results after edits.
No consent is collected because no execution exists. A future execution gate must
repeat exact fresh target/file/online checks and request explicit separate consent
for the named device/firmware with irreversible-loss/no-backup warning. No serial,
ECID or UDID appears in prepared-plan JSON; identifier presence is reported only.

## Worker lifetime

One cancellable worker shared with backup/discovery, no force termination. Firmware
IO/hash/preparation/rechecks run off the GUI thread; widgets updated only on main
thread. Edits can invalidate in-flight work. Close requests cancel and wait for
worker completion before widget destruction. Multi-gigabyte byte counts use Python
integer signals and scaled Qt progress, avoiding signed-32-bit bar overflow.

## v0.7
Downgrade is explicit ERASE intent, not unsigned downgrade. Runtime typed consent binds version context. Apple signing/SEP/baseband final checks remain pending. Secure native TLS profile required; see OPERATIONS-v0.7.md.

## v0.8
v0.8 entry command is changing, positional UDID only after exact combined consent. It may initiate a trust handshake; user handles device UI. Unknown hardware needs manual Recovery. Only expected source/mode transition permitted, all file/tool/hardware bindings retained. No active flasher kill.
