# v0.7 source/installer upgrade
Preserve older releases. This release adds real optional normal activation retry,
status diagnostics, explicit signed downgrade erase mode, documentary jailbreak
matrix and fixed CLI examples. It does not implement jailbreak/exploits/account
unlock. All physical operation tests remain mocked.

Important security prerequisite change: unpatched external upstream activation/
restore tools no longer pass active-operation gates because reviewed transport
turns TLS verification off. Build reviewed pinned native sources using
.github/workflows/native.yml and packaging/native recipes; require profile
ofr-tls-apple-2 + fingerprints. The Windows workflow accepts a successful same-repo
native_run_id and validates/copies its bundle. Without that input native tools
are NOT bundled. Read-only tools may remain externally installed. Never replace
USB drivers or disable OS protections on the app's advice. Windows unsigned
installer is experimental, not publisher-signed or a tested physical repair.

Install per user or run source; no existing backup modification. Default Keep
cannot execute. Choosing Downgrade never implicitly changes data preference.
Separate typed runtime consent is still needed and binds ECID/model/build/hash.
Older stock firmware must match hardware and be Apple-authorized at runtime.
