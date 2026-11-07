from contextlib import closing
import hashlib
import json
from pathlib import Path
import plistlib
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from openfonerecover.backup import Backup, BackupError
from openfonerecover.cli import main
from openfonerecover.devices import native_discover as discover
from openfonerecover.fixture import create_fixture


def content_snapshot(root):
    return {str(p.relative_to(root)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            for p in root.rglob("*") if p.is_file()}


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "backup"
        self.ids = create_fixture(self.root)

    def mutate(self, sql, values=()):
        with closing(sqlite3.connect(self.root / "Manifest.db")) as conn, conn:
            conn.execute(sql, values)

    def test_inspection_and_literal_filter(self):
        backup = Backup(self.root)
        self.assertEqual(backup.summary()["records"], 2)
        self.assertEqual(len(backup.records("NOTE")), 1)
        self.assertEqual(len(backup.records("%")), 0)
        self.assertEqual(len(backup.records(domain="HomeDomain")), 1)
        self.assertEqual(len(backup.records("' OR 1=1 --")), 0)

    def test_export_read_only_and_receipt(self):
        before = content_snapshot(self.root)
        backup = Backup(self.root)
        result = backup.export([self.ids[0]], self.base / "out")
        expected = backup.payload(backup.records("note")[0]).read_bytes()
        self.assertEqual((self.base / "out" / (self.ids[0] + ".bin")).read_bytes(), expected)
        self.assertEqual(result[0]["sha256"], hashlib.sha256(expected).hexdigest())
        self.assertEqual(content_snapshot(self.root), before)
        self.assertEqual(len(json.loads((self.base / "out/export-manifest.json").read_text())["files"]), 1)

    def test_existing_destination_never_overwritten(self):
        output = self.base / "out"
        output.mkdir()
        (output / "sentinel").write_text("keep")
        with self.assertRaises(BackupError):
            Backup(self.root).export(self.ids, output)
        self.assertEqual((output / "sentinel").read_text(), "keep")

    def test_source_destination_overlap(self):
        for path in (self.root, self.root / "output", self.base):
            with self.subTest(path=path), self.assertRaises(BackupError):
                Backup(self.root).export(self.ids, path)

    def test_missing_backup(self):
        with self.assertRaises(BackupError):
            Backup(self.base / "missing")

    def test_corrupt_database(self):
        (self.root / "Manifest.db").write_bytes(b"not sqlite")
        with self.assertRaises(BackupError):
            Backup(self.root)

    def test_missing_database(self):
        (self.root / "Manifest.db").unlink()
        with self.assertRaises(BackupError):
            Backup(self.root)

    def test_encrypted_rejected_before_database(self):
        with (self.root / "Manifest.plist").open("wb") as fh:
            plistlib.dump({"IsEncrypted": True}, fh)
        (self.root / "Manifest.db").write_bytes(b"ciphertext")
        with self.assertRaisesRegex(BackupError, "Encrypted"):
            Backup(self.root)

    def test_bad_or_missing_manifest(self):
        for data in (b"garbage", plistlib.dumps({}), plistlib.dumps({"IsEncrypted": "false"})):
            (self.root / "Manifest.plist").write_bytes(data)
            with self.assertRaises(BackupError):
                Backup(self.root)

    def test_traversal_and_nonportable_filenames(self):
        for path in ("../escape", "/absolute", "a/../../escape", "C:/escape", "a\\escape",
                     "a//b", "a/./b", "NUL.txt", "a/b:", "trailing.", "a\x00b"):
            with self.subTest(path=path):
                self.mutate("UPDATE Files SET relativePath=? WHERE fileID=?", (path, self.ids[0]))
                with self.assertRaises(BackupError):
                    Backup(self.root).export([self.ids[0]], self.base / "out")
                self.assertFalse((self.base / "out").exists())

    def test_domain_traversal(self):
        self.mutate("UPDATE Files SET domain='../outside'")
        with self.assertRaises(BackupError):
            Backup(self.root).records()

    def test_invalid_file_id(self):
        self.mutate("UPDATE Files SET fileID='../etc' WHERE fileID=?", (self.ids[0],))
        with self.assertRaises(BackupError):
            Backup(self.root).records()

    def test_symlink_payload(self):
        p = self.root / self.ids[0][:2] / self.ids[0]
        p.unlink()
        p.symlink_to(self.root / "Info.plist")
        with self.assertRaises(BackupError):
            Backup(self.root).export([self.ids[0]], self.base / "out")

    def test_symlink_backup_and_destination_ancestor(self):
        link = self.base / "linked"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(BackupError):
            Backup(link)
        link2 = self.base / "parent-link"
        link2.symlink_to(self.base, target_is_directory=True)
        with self.assertRaises(BackupError):
            Backup(self.root).export(self.ids, link2 / "out")

    def test_missing_payload_preflight(self):
        (self.root / self.ids[0][:2] / self.ids[0]).unlink()
        with self.assertRaises(BackupError):
            Backup(self.root).export(self.ids, self.base / "out")
        self.assertFalse((self.base / "out").exists())

    def test_flat_payload_supported(self):
        p = self.root / self.ids[0][:2] / self.ids[0]
        p.rename(self.root / self.ids[0])
        self.assertEqual(len(Backup(self.root).export([self.ids[0]], self.base / "out")), 1)

    def test_directory_record_not_exported(self):
        self.mutate("UPDATE Files SET flags=2 WHERE fileID=?", (self.ids[0],))
        with self.assertRaises(BackupError):
            Backup(self.root).export([self.ids[0]], self.base / "out")

    def test_empty_duplicate_unknown_selection(self):
        for ids in ([], [self.ids[0], self.ids[0]], ["a" * 40]):
            with self.subTest(ids=ids), self.assertRaises(BackupError):
                Backup(self.root).export(ids, self.base / "out")

    def test_active_sqlite_sidecars_rejected(self):
        (self.root / "Manifest.db-wal").write_bytes(b"active")
        with self.assertRaisesRegex(BackupError, "sidecars"):
            Backup(self.root)

    def test_database_opened_read_only(self):
        backup = Backup(self.root)
        conn = backup._connect()
        self.addCleanup(conn.close)
        with self.assertRaises(sqlite3.OperationalError):
            conn.execute("DELETE FROM Files")

    def test_fixture_deterministic_and_no_overwrite(self):
        other = self.base / "other"
        self.assertEqual(create_fixture(other), self.ids)
        first = {k: v[0] for k, v in content_snapshot(self.root).items()}
        second = {k: v[0] for k, v in content_snapshot(other).items()}
        self.assertEqual(first, second)
        with self.assertRaises(FileExistsError):
            create_fixture(self.root)

    def test_discovery_missing_dependency(self):
        with patch("openfonerecover.devices.shutil.which", return_value=None):
            self.assertEqual(discover()["status"], "missing_dependency")

    def test_discovery_no_device_and_error(self):
        with patch("openfonerecover.devices.shutil.which", return_value="/fake/idevice_id"), patch(
            "openfonerecover.devices.subprocess.run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = ""
            self.assertEqual(discover()["status"], "no_devices")
            run.return_value.returncode = 1
            run.return_value.stderr = "usbmux unavailable"
            self.assertEqual(discover()["status"], "error")

    def test_corrupt_xml_plist(self):
        (self.root / "Manifest.plist").write_bytes(b'<?xml version="1.0"?><plist><dict>')
        with self.assertRaises(BackupError):
            Backup(self.root)

    def test_symlink_manifest(self):
        p = self.root / "Manifest.plist"
        p.rename(self.root / "other.plist")
        p.symlink_to(self.root / "other.plist")
        with self.assertRaises(BackupError):
            Backup(self.root)

    def test_missing_schema(self):
        self.mutate("DROP TABLE Files")
        with self.assertRaises(BackupError):
            Backup(self.root)

    def test_symlink_shard_directory(self):
        shard = self.root / self.ids[0][:2]
        new = self.base / "shard"
        shard.rename(new)
        shard.symlink_to(new, target_is_directory=True)
        with self.assertRaises(BackupError):
            Backup(self.root).export([self.ids[0]], self.base / "out")

    def test_unsupported_flags(self):
        self.mutate("UPDATE Files SET flags=99 WHERE fileID=?", (self.ids[0],))
        with self.assertRaises(BackupError):
            Backup(self.root).records()

    def test_cli_error_code(self):
        self.assertEqual(main(["inspect", str(self.base / "missing")]), 2)


if __name__ == "__main__":
    unittest.main()
