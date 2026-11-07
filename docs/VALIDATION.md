> Historical v0.1 report. Current release: VALIDATION-v0.2.md.

# Validation — 7 November 2026, 16:40 IST

Environment: shared local Linux computer, CPython **3.13.5**, standard-library core.
Only clearly synthetic generated data was used; no real backup or physical iPhone.
Windows/macOS, Python 3.11, USB drivers and actual phone protocols remain untested.

## Exact results

- `python3 -W error::ResourceWarning -m unittest discover -s tests -v`:
  **29 tests passed**, latest recorded run **0.109 seconds**; see TEST-RESULTS.txt.
  The expected CLI-error test prints an error for a deliberately missing backup.
- `python3 -m compileall -q openfonerecover tests`: passed.
- CLI `--help`, `--version`, `capabilities`: exit 0.
- Synthetic fixture generation, inspection (2 inventory records), case-insensitive
  note filter (1 record), selected export: exit 0; verified exact bytes and SHA-256.
- A second export to the same existing destination: expected exit 2; no overwrite.
- Before/after backup content hashes identical; tests also verify source mtimes.
- `devices`: exit 0, truthful structured **missing_dependency** result because
  optional `idevice_id` is not installed. Mocked missing/no-device/error cases pass;
  no claim of real connected-device discovery.
- `gui`: expected exit 2 with optional dependency install guidance. PySide6 was not
  installed, so UI source was syntax-compiled but **not launched or GUI-tested**.
- Standard isolated package build/install with `pip install --no-deps` succeeded in
  `/workspace/openfonerecover-validation-venv`, a separate validation environment.
  Installed console command run from `/tmp` returned `0.1.0` and capabilities, exit 0.
  An earlier `--no-build-isolation` attempt failed because that clean Python 3.13
  environment lacked setuptools; standard pip build isolation resolved the missing
  build prerequisite. No user/global Python packages were changed.

Security cases: missing/corrupt database and metadata; encrypted-backup refusal;
read-only SQLite write refusal; literal SQL-safe search; missing payload; flat and
sharded payloads; unsafe/traversal/nonportable names; malicious domain/fileID;
symlink backup/metadata/payload/shard/output ancestor; unsupported flags and directory
records; empty/duplicate/unknown selections; active SQLite sidecars; output overlap
and existing-directory refusal; deterministic non-overwriting fixture generator.

The ZIP is assembled from an explicit source/document whitelist. No environment,
cache, compiled bytecode, build output, logs with real personal data, credentials,
real backup or downloaded review page is included. Source-check ZIP integrity and
extract/run tests again before delivery. See parent delivery summary for ZIP SHA-256.

## Remaining production blockers

No semantic category preview, encrypted-password integration, acquisition, iCloud,
live diagnostics or firmware repair exists. No unlock/exploit capability exists.
Use only private stable directories; concurrent hostile filesystem mutation, large
input resource exhaustion, power-loss atomicity and forensic access-time preservation
need additional hardening. No full backup-format or current-iOS compatibility claim.
