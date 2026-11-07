from contextlib import closing
import hashlib
import importlib.util
from pathlib import Path
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

from openfonerecover.backup import Backup, BackupError, OperationCancelled
from openfonerecover.fixture import create_fixture

ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('windows_builder',ROOT/'packaging/build_windows.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)


class V02SafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.root=self.base/'backup'
        self.ids=create_fixture(self.root)

    def test_cancel_before_export_no_output(self):
        cancel=Event();cancel.set()
        with self.assertRaises(OperationCancelled):
            Backup(self.root).export(self.ids,self.base/'out',cancel=cancel)
        self.assertFalse((self.base/'out').exists())

    def test_cancel_mid_export_no_success_receipt_source_unchanged(self):
        before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob('*') if p.is_file()}
        cancel=Event()
        def progress(done,total):cancel.set()
        with self.assertRaises(OperationCancelled):
            Backup(self.root).export(self.ids,self.base/'out',cancel=cancel,progress=progress)
        self.assertEqual(len(list((self.base/'out').glob('*.bin'))),1)
        self.assertFalse((self.base/'out/export-manifest.json').exists())
        after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before,after)

    def test_cancel_inventory(self):
        cancel=Event();cancel.set()
        with self.assertRaises(OperationCancelled):Backup(self.root).records(cancel=cancel)

    def test_bundled_install_export_refusal(self):
        install=self.base/'install';install.mkdir()
        (install/'OFR-BUNDLE.json').write_text('{}')
        with patch('openfonerecover.backup.__file__',str(install/'openfonerecover/backup.py')):
            with self.assertRaisesRegex(BackupError,'installation'):
                Backup(self.root).export(self.ids,install/'out')
        self.assertFalse((install/'out').exists())

    def test_packaging_archive_paths_and_non_pe(self):
        for name in ('../outside','/absolute',r'a\b','C:/outside'):
            with self.subTest(name=name),self.assertRaises(ValueError):builder.checked_relative(name)
        bad=self.base/'fake.exe';bad.write_bytes(b'\x7fELF'+b'\0'*64)
        with self.assertRaises(ValueError):builder.pe_machine(bad)

    def test_scoped_uninstall_list_no_recursive_delete(self):
        stage=self.base/'stage';(stage/'nested').mkdir(parents=True)
        (stage/'nested/file.txt').write_text('x')
        generated=self.base/'uninstall.nsh'
        builder.make_uninstall_list(stage,generated)
        text=generated.read_text()
        self.assertIn('Delete "$INSTDIR\\nested\\file.txt"',text)
        self.assertNotIn('RMDir /r',text)
        self.assertNotIn('Delete "$INSTDIR\\*"',text)

    def test_legacy_binary_builder_disabled_for_source_update(self):
        with self.assertRaisesRegex(SystemExit, 'source-only'):
            builder.main()
