"""Deterministic synthetic backup. No real device or personal information."""
from contextlib import closing
import hashlib
from pathlib import Path
import plistlib
import sqlite3

from .backup import absolute


def create_fixture(directory: str | Path) -> list[str]:
    root = absolute(directory)
    root.mkdir(mode=0o700)  # Must be NEW; cannot overwrite a real backup.
    for name, obj in {
        "Manifest.plist": {"IsEncrypted": False, "SyntheticFixture": True},
        "Info.plist": {"Device Name": "SYNTHETIC-NOT-A-DEVICE", "Product Type": "Synthetic1,1",
                       "Product Version": "fixture-only"},
        "Status.plist": {"SnapshotState": "finished", "SyntheticFixture": True},
    }.items():
        with (root / name).open("xb") as fh:
            plistlib.dump(obj, fh, fmt=plistlib.FMT_BINARY, sort_keys=True)
    ids = []
    with closing(sqlite3.connect(root / "Manifest.db")) as conn, conn:
        conn.execute("CREATE TABLE Files (fileID TEXT PRIMARY KEY, domain TEXT, relativePath TEXT, flags INTEGER, file BLOB)")
        for domain, path, payload in [
            ("HomeDomain", "Documents/synthetic-note.txt", b"SYNTHETIC fixture: no real personal data.\n"),
            ("CameraRollDomain", "Media/DCIM/100APPLE/synthetic-placeholder.txt", b"SYNTHETIC placeholder, not an image.\n"),
        ]:
            fid = hashlib.sha1(f"{domain}-{path}".encode()).hexdigest()
            ids.append(fid)
            (root / fid[:2]).mkdir(exist_ok=True)
            (root / fid[:2] / fid).write_bytes(payload)
            conn.execute("INSERT INTO Files VALUES (?, ?, ?, 1, ?)", (fid, domain, path, b""))
    return ids
