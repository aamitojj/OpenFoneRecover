"""Read-only discovery. USB visibility is not pairing, activation or data access."""
from __future__ import annotations
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
from .runtime import optional_tool
import subprocess
import sys
from xml.parsers.expat import ExpatError
from .device_details import sanitize_metadata

MAX_OUTPUT = 1024 * 1024
UDID = re.compile(r"[0-9a-fA-F-]{8,80}\Z")
# No user/device strings are ever interpolated into this command.
PNP_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$rows = @(Get-PnpDevice -PresentOnly -ErrorAction Stop |
 Where-Object { $_.InstanceId -match '^USB\\VID_05AC&' } |
 Select-Object Status, Class, FriendlyName, InstanceId)
ConvertTo-Json -InputObject $rows -Depth 3 -Compress
""".strip()


def _run(args: list[str], timeout: int = 12):
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                            errors="strict", timeout=timeout, check=False,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0) if sys.platform == 'win32' else 0)
    if len(result.stdout) > MAX_OUTPUT or len(result.stderr) > MAX_OUTPUT:
        raise ValueError("Backend response exceeds 1 MiB limit")
    return result


def _text(value, limit=160):
    if not isinstance(value, str):
        return ""
    return "".join(c for c in value if ord(c) >= 32)[:limit]


def native_discover(cancel=None) -> dict:
    binary = optional_tool("idevice_id")
    if binary is None:
        return {"status": "missing_dependency", "devices": [],
                "detail": "Optional libimobiledevice idevice_id not installed/on PATH"}
    try:
        result = _run([binary, "-l"])
        if result.returncode:
            return {"status": "error", "devices": [],
                    "detail": "USB service/backend error: " + _text(result.stderr, 1000)}
        ids = list(dict.fromkeys(line.strip() for line in result.stdout.splitlines() if line.strip()))
        if len(ids) > 32 or any(not UDID.fullmatch(i) for i in ids):
            raise ValueError("Malformed/oversized device identifier list")
        info_binary = optional_tool("ideviceinfo")
        devices = []
        for udid in ids:
            if cancel and cancel.is_set():
                break
            item = {"backend": "libimobiledevice", "identifier": udid, "identifier_kind": "UDID",
                    "label": "Apple mobile device (model unavailable)", "product_type": "",
                    "ios_version": "", "device_name": "", "usb_status": "enumerated",
                    "identity_status": "unavailable", "detail": "ideviceinfo not installed; no data access verified"}
            if info_binary:
                try:
                    # -s explicitly avoids automatic pairing. Never call idevicepair.
                    result = _run([info_binary, "-u", udid, "-s", "-x"], timeout=8)
                    if result.returncode:
                        item["detail"] = "Identity unavailable (locked/untrusted/service issue possible): " + _text(result.stderr, 600)
                    else:
                        info = plistlib.loads(result.stdout.encode("utf-8"))
                        if not isinstance(info, dict):
                            raise ValueError("Expected plist dictionary")
                        product = _text(info.get("ProductType"), 80)
                        if product and not re.fullmatch(r"[A-Za-z0-9,._-]{1,80}", product):
                            raise ValueError("Malformed ProductType")
                        item.update(product_type=product, ios_version=_text(info.get("ProductVersion"), 80),
                                    device_name=_text(info.get("DeviceName")),
                                    build_version=_text(info.get("BuildVersion"),80),
                                    hardware_model=_text(info.get("HardwareModel"),80),
                                    metadata=sanitize_metadata(info),
                                    metadata_provenance="Returned fields from ideviceinfo -s -x; absent values unknown; identifiers redacted; no lock-state diagnosis",
                                    identity_status="available" if product else "partial")
                        for key,source in (('ecid','UniqueChipID'),('chip_id','ChipID'),('board_id','BoardId')):
                            value=info.get(source)
                            if isinstance(value,int) and not isinstance(value,bool) and 0<=value<2**64:item[key]=value
                        if product:
                            item["label"] = product  # No guessed marketing-name table.
                        item["detail"] = "Read-only device metadata returned; trust/protected data access not verified"
                except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, UnicodeError,
                        plistlib.InvalidFileException, ExpatError, RecursionError) as exc:
                    item["detail"] = "Identity backend error: " + _text(str(exc), 600)
            devices.append(item)
        return {"status": "ok" if devices else "no_devices", "devices": devices,
                "detail": "USB enumeration only; no pairing, backup, unlock or restore performed"}
    except (OSError, subprocess.TimeoutExpired, ValueError, UnicodeError) as exc:
        return {"status": "error", "devices": [], "detail": _text(str(exc), 1000)}


def parse_pnp(text: str) -> list[dict]:
    if len(text) > MAX_OUTPUT:
        raise ValueError("PnP response too large")
    rows = json.loads(text.lstrip("\ufeff"))
    if rows is None:
        rows = []
    if isinstance(rows, dict):
        rows = [rows]  # Tolerate PowerShell singleton formatting.
    if not isinstance(rows, list) or len(rows) > 256:
        raise ValueError("Invalid PnP JSON array")
    devices = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid PnP device object")
        raw = row.get("InstanceId")
        if not isinstance(raw, str) or not raw.upper().startswith('USB\\VID_05AC&'):
            continue  # Never label non-Apple or non-USB nodes as Apple.
        identifier = _text(raw, 512)
        if identifier in seen:
            continue
        seen.add(identifier)
        status = _text(row.get("Status"), 40) or "Unknown"
        friendly = _text(row.get("FriendlyName"))
        devices.append({"backend": "Windows PnP", "identifier": identifier,
                        "identifier_kind": "PnP instance ID (not a model or verified UDID)",
                        "label": "Apple USB device (model unavailable)", "product_type": "",
                        "ios_version": "", "device_name": friendly, "usb_status": status,
                        "identity_status": "unavailable", "detail": (
                            "Driver/device issue reported; check Device Manager and Apple drivers. "
                            if status.upper() != "OK" else "USB interface visible. ") +
                            "May be iPhone, iPad, iPod or another Apple USB product; no trust/data access verified."})
    return devices


def windows_pnp() -> dict:
    # Prefer the OS-provided Windows PowerShell, never execute values from device names.
    root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    executable = root / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = _run([str(executable), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", PNP_SCRIPT], timeout=20)
        if result.returncode:
            return {"status": "error", "devices": [], "detail": "PnP query failed: " + _text(result.stderr, 800)}
        devices = parse_pnp(result.stdout)
        issue = any(d["usb_status"].upper() != "OK" for d in devices)
        return {"status": "driver_or_device_issue" if issue else "usb_candidates" if devices else "no_devices",
                "devices": devices, "detail": "Present Apple USB interfaces, not a count of physical iPhones; composite rows may duplicate"}
    except (OSError, subprocess.TimeoutExpired, ValueError, UnicodeError) as exc:
        return {"status": "error", "devices": [], "detail": "PnP unavailable: " + _text(str(exc), 800)}


def discover(cancel=None) -> dict:
    native = native_discover(cancel)
    if sys.platform != "win32" or (cancel and cancel.is_set()):
        return native
    pnp = windows_pnp()
    # Native rows carry identities. Preserve PnP diagnostics separately, not an inflated phone count.
    chosen = native if native["devices"] else pnp if pnp["devices"] else native
    status = chosen["status"]
    if not native["devices"] and not pnp["devices"]:
        status = "no_devices" if pnp["status"] == "no_devices" else "error"
    return {"status": status, "devices": chosen["devices"], "native": native, "pnp": pnp,
            "detail": f"Native: {native['status']} — {native['detail']}\nPnP: {pnp['status']} — {pnp['detail']}"}
