# v0.6 capability matrix

| Feature | Actual state | Boundaries |
|---|---|---|
| One-click detection / No Backup | Implemented read-only | Exposed fields only; generic Apple USB is not exact identity or proof of trust |
| Recovery/DFU observation | Optional installed irecovery query | Hardware untested; no lock-state inference |
| Local firmware inspect/preflight | Implemented | Metadata/hash do not establish authenticity/signing |
| Signed ERASE executor | EXPERIMENTAL real optional backend path | Current trusted tools NOT bundled; exact observed iPhone/board/chip/ECID, stock variant and separate typed consent; Apple authorization upstream |
| Keep My Data execution | Disabled | No validated non-erasing contract; no fallback to erase |
| Completed unencrypted backup export | Implemented | Existing files only; no overwrite/source writes |
| Protected/deleted data without backup | Unsupported | No decryption/cracking/raw flash access |
| Universal lock removal | Unsupported | Activation Lock/carrier/MDM remain official owner/carrier/organization matters |
| Hardware repair | Not implemented | Firmware success is not proof of physical repair |
| Windows installer | Genuine Inno workflow | Unsigned; see actual version-specific CI artifacts; no physical-iPhone validation |

See RESTORE-v0.6.md for exact process, native prerequisites, primary sources and
safety limits; VALIDATION-v0.6.md for mocked vs actual Windows evidence.

## v0.7 supersedes historical active-operation entries
Activation status and normal Apple retry adapter implemented; secure reviewed native stack required. Explicit downgrade ERASE uses real targeted backend with runtime confirmation and Apple authorization pending. Keep update disabled. Jailbreak is documentation-only checker, never executor. Carrier lock remains UNKNOWN except owner official Settings/carrier check. Native bundling requires actual CI runtime evidence; see WINDOWS-v0.7.md.

## v0.8
v0.8 adds a simple firmware wizard and guarded normal-to-Recovery transition (exact observed identity + separate entry/erase consent). Read-only checks auto-prepare; no unsigned boot. Boot/phone usability remains UNKNOWN after backend exit without observation.
