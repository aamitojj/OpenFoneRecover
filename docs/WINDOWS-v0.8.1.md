# v0.8.1 experimental unsigned Windows bugfix build

This is a bounded fix of the three v0.8 audit findings, not a new repair promise.
Original authorization ages must be >=0 and strictly <300 seconds at each new
changing launch, after firmware/tool hashes and fresh identity reads. Re-entry,
normal-to-Recovery delegation and activation attempts never silently renew consent.
An already-running restore is never killed because its original consent aged out.
Process spawning has unavoidable OS scheduling/race limits; this is not an atomic
OS transaction or protection against a privileged process changing files/memory.

Home advanced symptom and data-preference signals regenerate visible guidance.
The main Firmware workflow still defaults to Keep/inspection; erase selection is
not typed consent. Separate Guidance generation remains available. CLI preparation
reports actual verified native manifest/context; missing/corrupt secure tools fail
closed without silently accepting PATH tools. Installed EXE is GUI-only; fixed
terminal commands run through the Python source package, not EXE arguments.

Build uses the UNCHANGED v0.8 pinned secure six-tool native stack, commit
01f35d088ae5b86460df46a93b2b09a8150eb658, native run 42448273147.
The complete matching native-corresponding-source.zip, licences, eight upstream
pins, 20 official runtime source packages and ofr-tls-apple-2 profile are retained.
The source archive is identical to v0.8 (SHA256
c08d7a7452ff3fddb77a540462c93f6101798a177d322f387e00ca9df945a09e).
The v0.8 release/source links remain accessible; v0.8.1 supplies the same archive.
See [v0.8 Windows prerequisites/licensing](WINDOWS-v0.8.md) and
[operations](OPERATIONS-v0.8.md). Official Trust guidance is
https://support.apple.com/en-us/109054 ; Apple Mobile Device Service guidance is
https://support.apple.com/en-us/102347 (correcting the old v0.8 document label).

Release acceptance requires Linux, extracted-source and actual Windows tests,
frozen and installed GUI with spaced paths outside source/stripped native PATH,
installation/uninstallation, six native version/provenance checks and read-only
no-device queries. Exact completed counts/hashes/run/commit are in the release's
validation JSON, not assumed from this build recipe. All changing-operation tests
are mocked. A no-device Windows runner is NOT USB/driver/real-phone validation.

No phone or real IPSW was supplied. No physical restore, entry, activation or
jailbreak is tested. Keep preserving update and postrestore boot observation remain
absent; no unsigned downgrade or lock bypass. Standard native restore handles
reboot, but exit0 is only backend completion. User-PC failure cause remains unknown.
