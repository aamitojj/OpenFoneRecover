# v0.4 validation — 7 November 2026 (IST)

## Actual environment and results

- Linux x86-64, CPython 3.13.5, existing isolated PySide6-Essentials/Shiboken/Qt
  6.10.3 environment. Python 3.11+ is the declared source target, not a claim all
  interpreter/platform combinations were exercised. No package/compiler downloads.
- Full regression: `QT_QPA_PLATFORM=offscreen python -W error::ResourceWarning
  -m unittest discover -s tests -v`: **144 tests passed in 1.027 seconds**.
  All 84 previous tests retained; 60 added (51 firmware/core, 9 GUI).
  Full output: TEST-RESULTS-v0.4.txt.
- `python -m compileall -q openfonerecover tests packaging`: passed.
- CLI version/help: 0.4.0; firmware-inspect and recovery-prepare produced correct
  synthetic reports. Default keep and explicit erase preferences remain BLOCKED;
  recovery-execute returned error exit 2 without a backend call.
- Actual offscreen GUI worker rendered Device Recovery using synthetic metadata
  and explicitly manual identity. Coincident manual inputs remain INCOMPLETE.
  Screenshot outside source ZIP: openfonerecover-v0.4-linux-device-recovery.png.
  It is a Linux screenshot, not Windows or real device/firmware validation.
- Smoke output: SMOKE-RESULTS-v0.4.txt. No real native-tool query or restore was
  invoked, including help/version/no-action/dry-run. Runtime inspection/preflight
  and binding recheck exercised with network/process constructors forbidden.

## Coverage

Ordinary/ZIP64 directories; central count/size limits and misleading entry counts
before ZipFile allocation; missing/corrupt/duplicate/case-aliased/non-root/encrypted
metadata; unsafe paths/symlinks; XML entity/depth/key checks; binary plist/object
alias bounds; hardware/product/version parsing; missing fields; ambiguous identities;
manual/observed/generic identity separation; product/board/chip mismatch; exact
variant/RestoreBehavior with no keep-to-erase fallback; hash/chunk/progress/cancel;
file mutation during work and after preparation; restored-time/digest-only tamper
detection; frozen plan fields; no-backup/erase warnings; no identifier leakage in
summary; always-disabled execute; async UI workflows, stale-result rejection, plan
invalidation, file recheck failure, close/cancel lifetime and >2GB Qt progress.
Existing backup traversal/overwrite/read-only/export and discovery safety tests
remain passing.

## Explicit limits

No Windows computer, physical iPhone, real firmware/large IPSW, Apple signing
request or restore transaction was tested. ZIP64 and metadata tests are synthetic;
large-count/progress/chunk limits are tested with bounded fixtures/mocks, not a
multi-gigabyte firmware benchmark. Local hashes do not prove Apple authenticity,
complete payload integrity or signing. Upstream default update may erase; execution
is disabled with exact reasons in FIRMWARE-RESEARCH.md. No data preservation or
lock-removal claim. A future executor needs fresh exact device and file binding,
validated backend/driver behavior, online Apple authorization and separate explicit
irreversible-loss confirmation.

Historical Windows QtCore/Wine and NSIS/proxy blockers remain; no retry/circumvention
or huge rebuilt bundle. Source-only upgrade, not an installer or patched portable.
Previous release archives preserved. No remote repo, publication, external message,
credential collection or device-changing operation performed.

The final source ZIP is CRC/hash-manifest checked, independently extracted and
its full tests run again before delivery. Exact artifact SHA256/size and extracted
test result are reported externally rather than as a circular self-hash.
