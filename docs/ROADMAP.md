# Phased roadmap and acceptance gates

1. **v0.1 (preserved initial release):** safe local unencrypted backup inventory/export and synthetic
   tests; optional discovery/UI source. Not a full recovery/repair product.
2. **v0.2 (historical source/portable preview):** threaded desktop views, Windows PnP fallback/native read-only identity, pinned Windows portable preview and NSIS build kit; GUI offscreen tested. Next gates: actual Windows/macOS validation (no CI account registration authorized); Python 3.11+ matrix; large manifests,
   background UI tasks, progress/cancel, resource limits, more malformed input fuzzing,
   junction/reparse-point and race-hardening review, output completion markers. Review
   package/wheel licences and produce reproducible locked platform distributions.
3. **Supplied-password encryption:** evaluate iphone_backup_decrypt pinned to a reviewed
   revision; isolated decryption workspace, preserve MIT/BSD notices, known-answer
   encrypted synthetic fixtures, wrong-password tests, no password logging/storage or
   command-line exposure, no cracking; wipe policy requiring user approval, no silent
   deletion. Never pretend backup-password recovery exists.
4. **Category parsers:** contacts first, then messages/attachments and photos metadata;
   read-only SQLite adapters with schema/version tests and documented coverage; distinguish
   current rows, tombstones, cached thumbnails and actual backed-up full-resolution files.
   Add vCard/CSV/JSON previews/exports with spreadsheet-formula escaping and data minimization.
   No claims that all calendars, calls, messengers or app documents are recoverable.
5. **Owner-authorized acquisition and diagnostics:** vetted pinned device adapter with
   trust/driver/OS checks, disconnected/locked/no-device tests, explicit consent and
   encryption settings, no changed lock state. Introduce actual fixture-backed diagnostics
   only after platform and hardware tests. iCloud only if a legitimate supported route
   exists; prefer official owner exports over undocumented account APIs.
6. **Separately designed repair:** first a read-only compatibility/signing planner;
   later explicit action-specific owner confirmation and ERASE warnings, backup validation,
   power/cable checks, official signed matching IPSW, Apple authorization, interruption
   and recovery plan. No downgrade promise, Activation Lock removal, exploit or universal
   no-data-loss claim. Independent threat/safety review before any active erase/flash API.

Blocking inputs for device claims: an owner-provided model/iOS and exact state, a
physically available test device with consent, authorized backup samples, and Windows/
macOS runners. Finish each acceptance gate before changing “planned” to “implemented.”

## v0.3 (current source-only release)

Condition-specific source-cited guidance and optional read-only mode-query parsing
are implemented/tested. They are not unlocking or active repair. Future gates:
actual authorized hardware query validation; installed-tool version provenance;
real Windows native-DLL/driver tests; separate threat-reviewed restore planning
with hard erase gates before any active API. Device-specific research remains
gated on exact model/build/state, authorization, licences and reproducible tests.
No expansion to universal bypass or unsupported hardware repair.

## v0.4 current / next execution gates

Local firmware inspection/preflight works. Actual execution remains disabled.
Next: real signed IPSW validation fixtures; authorized exact-model hardware and
Windows Qt/driver testing; pinned supported upstream contract; no-fallback exact
variant checks; fresh target/ECID reconnect binding; online Apple authorization;
independent irreversible-loss consent gate and transaction/race design. No custom
firmware or signing/Activation Lock bypass promised.

## v0.5 remaining gates

One-click no-backup scan is implemented, not one-click destructive repair.
Every-detail discovery is limited by device mode/trust/backend/driver exposure.
Next: authorized physical iPhone/Windows 10/11 driver validation, long inventory
pagination, reviewed extra diagnostics domains, and separately verified firmware
execution transaction/consent gates. No hardware-fault or lock-removal guarantee.
