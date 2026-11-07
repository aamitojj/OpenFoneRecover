"""Read-only, snapshot-oriented iTunes/Finder Manifest.db inspection.

No payload is executed, deserialized as Python, or written back to the backup.
Output uses generated file-ID names, never untrusted backup filenames.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import sqlite3
import stat
import sys
from xml.parsers.expat import ExpatError


class BackupError(ValueError):
    """Invalid, unsupported, unsafe, or incomplete backup operation."""


class OperationCancelled(BackupError):
    """Cooperative cancellation; newly created export output may be partial."""


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise OperationCancelled("Operation cancelled; any new export directory may contain partial files")


_ID = re.compile(r"[0-9a-f]{40}\Z")
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
             *(f"LPT{i}" for i in range(1, 10))}


def no_links(path: Path) -> None:
    """Reject symlinks (including ancestors) and Windows junctions."""
    for part in [path, *path.parents]:
        if part.is_symlink() or (hasattr(part, "is_junction") and part.is_junction()):
            raise BackupError(f"Symlink/junction not allowed: {part}")


def absolute(path: str | Path) -> Path:
    p = Path(os.path.abspath(os.fspath(path)))
    no_links(p)
    # Canonicalize Windows 8.3 aliases/case after refusing links/junctions.
    return p.resolve(strict=False)


def safe_name(value: str, *, path: bool = False, empty: bool = False) -> None:
    if not isinstance(value, str) or (not value and not empty):
        raise BackupError("Missing domain/path")
    if not value and empty:
        return
    if value.startswith("/") or "\\" in value or any(ord(c) < 32 for c in value):
        raise BackupError("Unsafe record path")
    parts = value.split("/") if path else [value]
    for p in parts:
        if (p in ("", ".", "..") or any(c in p for c in '<>:"|?*') or
                "/" in p or p.endswith((".", " ")) or p.split(".")[0].upper() in _RESERVED):
            raise BackupError("Unsafe or non-portable record path")


@dataclass(frozen=True)
class Record:
    file_id: str
    domain: str
    relative_path: str
    flags: int

    def validate(self) -> None:
        if type(self.flags) is not int or self.flags not in (1, 2, 4):
            raise BackupError("Unsupported record flags (expected file/directory/symlink metadata)")
        if not isinstance(self.file_id, str) or not _ID.fullmatch(self.file_id):
            raise BackupError("Invalid fileID: expected lowercase 40-character hex")
        safe_name(self.domain)
        safe_name(self.relative_path, path=True, empty=self.flags != 1)


class Backup:
    def __init__(self, directory: str | Path):
        self.root = absolute(directory)
        if not self.root.is_dir():
            raise BackupError("Backup directory does not exist")
        self.manifest = self._plist("Manifest.plist", required=True)
        encrypted = self.manifest.get("IsEncrypted")
        if not isinstance(encrypted, bool):
            raise BackupError("Manifest.plist must declare boolean IsEncrypted")
        if encrypted:
            raise BackupError("Encrypted backup unsupported in v0.1; supplied-password support is planned")
        self.info = self._plist("Info.plist")
        self.status = self._plist("Status.plist")
        self.db = self.root / "Manifest.db"
        self._regular(self.db)
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(self.db) + suffix)
            if sidecar.exists() or sidecar.is_symlink():
                raise BackupError("Active SQLite sidecars found: use a completed, quiescent backup copy")
        try:
            with closing(self._connect()) as conn:
                cols = {r[1] for r in conn.execute("PRAGMA table_info(Files)")}
                if not {"fileID", "domain", "relativePath", "flags"}.issubset(cols):
                    raise BackupError("Manifest.db lacks supported Files schema")
                if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise BackupError("Manifest.db integrity check failed")
        except sqlite3.Error as exc:
            raise BackupError(f"Invalid Manifest.db: {exc}") from exc

    @staticmethod
    def _regular(path: Path) -> None:
        no_links(path)
        try:
            mode = path.stat().st_mode
        except OSError as exc:
            raise BackupError(f"Missing/unreadable file: {path.name}") from exc
        if not stat.S_ISREG(mode):
            raise BackupError(f"Not a regular file: {path.name}")

    def _plist(self, name: str, required: bool = False) -> dict:
        p = self.root / name
        if not p.exists() and not p.is_symlink() and not required:
            return {}
        self._regular(p)
        if p.stat().st_size > 16 * 1024 * 1024:
            raise BackupError(f"Metadata too large: {name}")
        try:
            with p.open("rb") as fh:
                result = plistlib.load(fh)
            if not isinstance(result, dict):
                raise BackupError(f"Expected dictionary: {name}")
            return result
        except (plistlib.InvalidFileException, ValueError, TypeError, OverflowError, RecursionError, ExpatError) as exc:
            raise BackupError(f"Invalid metadata: {name}") from exc

    def _connect(self) -> sqlite3.Connection:
        self._regular(self.db)
        conn = sqlite3.connect(self.db.as_uri() + "?mode=ro&immutable=1", uri=True)
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA trusted_schema=OFF")
        return conn

    def records(self, search: str = "", domain: str | None = None, cancel=None) -> list[Record]:
        # instr gives literal substring semantics, not wildcard or SQL semantics.
        sql = "SELECT fileID, domain, relativePath, flags FROM Files WHERE "
        sql += "(instr(lower(relativePath), lower(?)) > 0 OR instr(lower(domain), lower(?)) > 0)"
        params: list = [search, search]
        if domain is not None:
            sql += " AND domain = ?"
            params.append(domain)
        sql += " ORDER BY domain, relativePath, fileID"
        try:
            with closing(self._connect()) as conn:
                result = []
                for row in conn.execute(sql, params):
                    check_cancel(cancel)
                    result.append(Record(*row))
            for record in result:
                record.validate()
            return result
        except sqlite3.Error as exc:
            raise BackupError(f"Cannot read inventory: {exc}") from exc

    def summary(self) -> dict:
        return {"encrypted": False, "device_name": self.info.get("Device Name"),
                "product_type": self.info.get("Product Type"),
                "ios_version": self.info.get("Product Version"),
                "snapshot_state": self.status.get("SnapshotState", "unknown"),
                "records": len(self.records()),
                "notice": "Backup file inventory only; not deleted-data recovery. Names may be personal."}

    def payload(self, record: Record) -> Path:
        record.validate()
        if record.flags != 1:
            raise BackupError("Only regular-file records (flags=1) can be exported")
        split = self.root / record.file_id[:2] / record.file_id
        flat = self.root / record.file_id
        # Never silently fall through a malicious/missing split symlink.
        no_links(split)
        p = split if split.exists() else flat
        self._regular(p)
        return p

    def export(self, file_ids: list[str], destination: str | Path, cancel=None, progress=None) -> list[dict]:
        """Export selected IDs into a NEW directory using ID.bin filenames.

        All records/payloads are checked before creating the destination. If IO
        fails mid-copy, the new directory may contain partial output; never reuse it.
        """
        check_cancel(cancel)
        if not file_ids or len(file_ids) != len(set(file_ids)):
            raise BackupError("Select at least one unique fileID")
        target = absolute(destination)
        if target == self.root or target.is_relative_to(self.root) or self.root.is_relative_to(target):
            raise BackupError("Export directory must be separate from the source backup")
        install_root = Path(__file__).resolve().parent.parent
        frozen_root = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else None
        if ((install_root / "OFR-BUNDLE.json").is_file() and target.is_relative_to(install_root)) or (frozen_root is not None and target.is_relative_to(frozen_root)):
            raise BackupError("Do not export into the app installation directory")
        if target.exists() or target.is_symlink():
            raise BackupError("Export directory already exists; choose a NEW directory")
        if not target.parent.is_dir():
            raise BackupError("Export parent must already exist")
        records = self.records(cancel=cancel)
        index = {}
        for record in records:
            if record.file_id in index:
                raise BackupError("Duplicate fileID in manifest")
            index[record.file_id] = record
        selected = []
        for fid in file_ids:
            if fid not in index:
                raise BackupError(f"Unknown fileID: {fid}")
            rec = index[fid]
            selected.append((rec, self.payload(rec)))
        check_cancel(cancel)
        target.mkdir(mode=0o700)
        receipt = []
        for rec, source in selected:
            check_cancel(cancel)
            self._regular(source)
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
            fd = os.open(source, flags)
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise BackupError("Payload changed to non-regular file")
                output = target / (rec.file_id + ".bin")
                digest = hashlib.sha256()
                with os.fdopen(fd, "rb", closefd=False) as src, output.open("xb") as dst:
                    while chunk := src.read(1024 * 1024):
                        check_cancel(cancel)
                        digest.update(chunk)
                        dst.write(chunk)
                receipt.append({**asdict(rec), "output": output.name,
                                "sha256": digest.hexdigest(), "bytes": output.stat().st_size})
            finally:
                os.close(fd)
            if progress:
                progress(len(receipt), len(selected))
        check_cancel(cancel)
        with (target / "export-manifest.json").open("x", encoding="utf-8") as fh:
            json.dump({"format": 1, "notice": "Sensitive local backup data; no device restore performed",
                       "files": receipt}, fh, ensure_ascii=True, indent=2)
        return receipt
