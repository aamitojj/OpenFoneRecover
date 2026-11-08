# v0.7 primary research / operation contract
Retrieved 8 November 2026. Vendor/protocol claims are not hardware validation.

## Exact reviewed upstream source
- Activation CLI and default Apple workflow:
  https://github.com/libimobiledevice/libideviceactivation/blob/9ca1851a499854033bbaf5f1f7c9b13b93cc7c8e/tools/ideviceactivation.c
- Activation networking/default albert.apple.com HTTPS endpoints:
  https://github.com/libimobiledevice/libideviceactivation/blob/9ca1851a499854033bbaf5f1f7c9b13b93cc7c8e/src/activation.c
- Read-only simple ideviceinfo query (-s avoids auto-pairing):
  https://github.com/libimobiledevice/libimobiledevice/blob/fa0f79190142bc309307967c058f89c1b36eb6b8/tools/ideviceinfo.c
- Restore CLI/help/erase/variant/ecid/no-input:
  https://github.com/libimobiledevice/idevicerestore/blob/ae8cfb4aa919000b283a0fe7db96b1a321a010d3/src/idevicerestore.c
- Apple TSS transport, TLS-off and HTTP fallback found in reviewed source:
  https://github.com/libimobiledevice/libtatsu/blob/d8928042bcbb7048bc87a994d3e84c29eacf2f32/src/tss.c
- Exact product/chip registry:
  https://github.com/libimobiledevice/libirecovery/blob/3301fe7d834a485b368cd7edf20f7535d6d598b4/src/libirecovery.c
- Windows native trust store curl option:
  https://curl.se/libcurl/c/CURLOPT_SSL_OPTIONS.html
- Official MSYS2 toolchain/packages: https://www.msys2.org/docs/environments/
  and https://packages.msys2.org/ ; official source archives https://repo.msys2.org/mingw/sources/

Activation `state` is NOT used: inspected source starts a handshake/service and
can print state while returning an error. We query exposed ActivationState through
simple ideviceinfo instead. State is NOT an Activation Lock or carrier diagnosis.
Normal retry invokes only `activate --udid EXACT_UDID --batch`. Batch refuses
interactive fields: owner handles Apple-account/setup challenges on the phone.
No --service/server/force or credential collection. Exit0 alone is not activated;
fresh bound status is read back. Status can be inaccessible before trust/setup.

## Security change, not a claim unpatched upstream is secure
Reviewed activation/TSS disable peer TLS verification, and TSS rotates HTTP URLs.
Only our pinned `ofr-tls-apple-2` build is accepted for active operation. Patches
turn ON peer/hostname verification, enable Windows native CA trust, turn OFF
activation redirects, replace TSS HTTP fallbacks with HTTPS, and bound activation
requests/timeouts. Full exact source pin set in packaging/native/pins.json;
patches are exact-match and fail if upstream changes. Help/version only in CI;
no activation/restore command runs. SHA256 binds files, not code authenticity.
A local administrator/compromised OS can still replace app/provenance; no security
sandbox or signed-publisher guarantee is claimed. DLL hashes rechecked before run.

## Downgrade
Same real ERASE restore transaction as v0.6; explicit downgrade intent and current
version context are consent-bound. Observed current iOS requires fresh normal-mode
ECID/product/board evidence; manual values stay unverified. Recovery/DFU may not
expose current iOS, so the route remains generic signed erase without a verified
version-reduction claim. Same/newer known target is refused as downgrade. No
implicit Keep->Erase switch, unsigned/custom/SHSH/nonce workflow, catalogue lookup,
or firmware download. Apple authorization remains UNKNOWN until backend TSS/secure
boot checks. Apple signing/SEP/baseband may reject even locally matching metadata.
IPSW plist is untrusted; hash is not authenticity. Full metadata/hash + fresh exact
target/tool revalidation precedes process spawn. Active backend is never killed on
UI close/cancel/timeout; wait for completion without unplugging. Remaining file/
USB race and external OS/backend risks cannot be eliminated by this wrapper.

## Conservative jailbreak matrix: checker ONLY
- https://github.com/palera1n/palera1n/blob/3ba32c40dbd90b9bcff1a71b5f9ee26c3388b0ad/README.md
- https://github.com/opa334/Dopamine/blob/5b1d2c1c3bf54dd8e3641d29c60cd3a0c13cde88/README.md
- https://checkra.in/ (0.12.4 beta conservative upper release14.5)
- Build cross-check supplementary catalogue:
  https://gist.github.com/Siguza/0331c183c8c59e4850cd0b62fd501424
Bounded iPhone A9–A15 subset with exact product/chip and stable build allowlist.
Palera1n 15–16.7.1 subset, Linux/macOS/DFU; checkra1n 12–14.5 subset,
Linux/macOS/DFU; Dopamine 15–17.3.1 conservative current README subset,
on-device/normal. This is deliberately NOT full upstream support. Unknown builds,
beta/RC, mismatched chip, impossible version/device, Windows/WSL, wrong mode or
stale>30day snapshot are not green support. A11 security-state/reset and
installation prerequisites still need project-specific research. No exploit
binaries are copied, fetched, bundled or run, so no jailbreak code licence is
incorporated. Candidate means documentation only, not tested on hardware, not
Activation Lock release or encrypted data recovery.

## Apple primary boundaries
- Activation troubleshooting: https://support.apple.com/en-us/109326
- Only carrier unlocks; official Settings check:
  https://support.apple.com/en-us/109316
- Restore erases: https://support.apple.com/en-us/118106
- Signed personalized updates/anti-rollback:
  https://support.apple.com/guide/security/secure-software-updates-secf683e0b36/web
No SIM Ready/carrier bundle proves unlocked. MDM belongs to organization admin;
SIM PIN/PUK belongs to SIM/carrier. No lock status inferred from USB.

## Licensing/distribution
Original app MIT. ideviceactivation CLI GPLv3+ and activation library LGPL2.1+;
other native source licences retained individually. Native EXEs are separate
processes; DLLs dynamically replaceable. Build stages exact upstream tarballs,
modified source, recipes, source-package archives for official MSYS2 runtime DLLs,
licences and hashes. Refuse binary distribution if a corresponding source archive
cannot be obtained within bounds. A binary release must provide the matching
native-corresponding-source.zip beside installer. No Apple proprietary drivers.
