"""Honest, machine-readable v0.5 feature status."""
CAPABILITIES = {
    "unencrypted_backup_inventory_export": "implemented; completed Manifest.db backups only",
    "device_discovery": "implemented: Windows Apple USB candidate fallback; optional idevice_id + ideviceinfo -s identity; not hardware-tested",
    "recovery_dfu_query": "implemented optional installed irecovery -q adapter; read-only, no hardware validation",
    "condition_specific_planner": "implemented conditional guidance with sources and erase warnings; NO lock or repair action",
    "windows_distribution": "Windows-native GitHub Actions installer pipeline; exact build/install/runtime evidence is in its run artifacts. No physical-iPhone validation; historical v0.2 Wine failure remains historical.",
    "desktop_ui": "implemented PySide6 Devices/Backups/Recovery Guidance/Device Recovery/Capabilities UI; Linux offscreen tested, not Windows-tested",
    "category_previews": "planned; no contacts/messages/media parser yet",
    "encrypted_backup_with_supplied_password": "planned; explicitly rejected in v0.5",
    "authorized_backup_acquisition": "planned; device unlocked/trusted and service availability required",
    "diagnostics": "planned interface only",
    "signed_firmware_repair": "local inspection/preflight implemented; restore execution disabled; may erase; no active command",
    "icloud": "not implemented; only future legitimately supported owner-authorized paths",
    "raw_deleted_data": "unsupported; inventory is not raw flash recovery",
    "passcode_bypass": "unsupported; use official Apple recovery, often erases data",
    "activation_lock_bypass": "unsupported; Apple Account/prior owner/Apple proof-of-purchase route",
    "carrier_bypass": "unsupported; request unlock from carrier",
    "already_activated_offline_use": "device/app-dependent; no bypass needed for available local functions",
    "unactivated_offline_use": "unsupported; no universal offline activation claim",
}

CAPABILITIES.update({
    "Device Recovery: local firmware inspection": "IMPLEMENTED: bounded local XML/binary BuildManifest inspection, ordinary/ZIP64 directory bounds and cancellable streaming SHA256. NOT firmware authentication/payload/signing validation.",
    "Device Recovery: preparation": "IMPLEMENTED: immutable device/file/preference snapshot, manual vs observed identity separation, exact retail variant/board checks, unknown/mismatch/ambiguity handling, rehash validation. All execution BLOCKED; signing UNKNOWN.",
    "Keep My Data / Erase Device": "IMPLEMENTED preference selection only; keep is default, not guaranteed preservation. Erase is NOT consent. No active restore/erase path.",
    "Firmware execution": "DISABLED: no validated device-bound backend transaction/online Apple authorization. Upstream default update can fall back to erase. Separate future explicit device+firmware+irreversible-loss confirmation required.",
    "v0.5 Windows delivery": "PRIVATE GitHub Windows-native build requested; check the linked workflow evidence for actual installer outcome. No real iPhone or real IPSW validation.",
})

CAPABILITIES.update({"no_backup_recovery": "IMPLEMENTED one-click read-only normal USB/recovery scan, conditional guidance and firmware preflight navigation. No backup required; no active repair/erase or protected-data access.", "extended_device_metadata": "IMPLEMENTED minimized ideviceinfo fields with provenance; unknown/sensitive/complex values withheld. Not every field is available on every trust/mode/driver state."})
