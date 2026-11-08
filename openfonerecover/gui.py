"""Optional desktop UI. Worker threads never touch widgets or force-stop an IO job."""
from __future__ import annotations
import json
from pathlib import Path
import platform
import sys
from threading import Event

from . import __version__
from .backup import Backup, BackupError, check_cancel
from .capabilities import CAPABILITIES
from .devices import discover
from .no_backup import scan_no_backup,scan_summary,scan_details,scan_rows
from .planner import CONDITIONS, build_plan, format_plan
from .recovery_info import query_recovery
from .device_details import device_summary

try:
    from PySide6.QtCore import (QAbstractTableModel, QModelIndex, QObject, Qt,
                               QSortFilterProxyModel, QThread, Signal, Slot)
    from PySide6.QtWidgets import (QApplication, QAbstractItemView, QComboBox, QFileDialog, QFormLayout, QHBoxLayout,
        QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
        QPushButton, QSplitter, QTableView, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)
except ImportError as exc:
    raise RuntimeError('GUI unavailable. Install with: pip install ".[gui]"') from exc


class Worker(QThread):
    completed = Signal(object)
    failed = Signal(str)
    progress = Signal(object, object)

    def __init__(self, work, parent=None):
        super().__init__(parent)
        self.work = work
        self.cancel = Event()

    def run(self):
        try:
            result = self.work(self.cancel, self.progress.emit)
            self.completed.emit(result)
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")


class InventoryModel(QAbstractTableModel):
    headers = ["File ID", "Domain", "Backup path", "Record type"]

    def __init__(self, records=(), parent=None):
        super().__init__(parent)
        self.records = list(records)

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.records)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.headers[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return None
        rec = self.records[index.row()]
        return (rec.file_id, rec.domain, rec.relative_path,
                {1: "file", 2: "directory", 4: "symlink metadata"}.get(rec.flags, str(rec.flags)))[index.column()]

    def replace(self, records):
        self.beginResetModel()
        self.records = list(records)
        self.endResetModel()


class DeviceModel(QAbstractTableModel):
    headers = ["Reported product / generic candidate", "Device / OS driver name", "OS version", "USB state", "Identity", "Identifier (not a model)"]
    keys = ["label", "device_name", "ios_version", "usb_status", "identity_status", "identifier"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.devices = []

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.devices)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.headers[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return self.devices[index.row()].get(self.keys[index.column()], "")
        return None

    def replace(self, devices):
        self.beginResetModel()
        self.devices = devices
        self.endResetModel()


STYLE = """
QWidget {font-family:'Segoe UI',sans-serif;font-size:13px;color:#24324b;background:#f4f7fc;}
QLabel#hero {font-size:28px;font-weight:700;color:#193155;}
QLabel#subtitle {color:#63738d;padding-bottom:8px;}
QLabel#warning {background:#fff0d8;color:#7b440c;padding:15px;border-radius:12px;border:1px solid #f0c583;}
QPushButton {background:white;border:1px solid #c7d4e7;border-bottom: 4px solid #b8c9df;border-radius:10px;padding:11px 16px;color:#28476d;}
QPushButton:hover {background:#e5edfc;} QPushButton:pressed {border-bottom:1px solid #9fb2ce;padding-top:13px;}
QPushButton:focus {border:2px solid #3677de;} QPushButton:disabled {color:#8b97a8;background:#e9eef6;}
QPushButton#primary {background:#306bd3;color:white;font-size:17px;font-weight:600;min-height:30px;}
QLineEdit,QPlainTextEdit,QTextBrowser,QTableView,QComboBox {background:white;border:1px solid #ccd7e6;border-radius:7px;padding:7px;}
QHeaderView::section {background:#e5edf8;border:0;padding:8px;}
QTabWidget::pane {border:0;} QProgressBar {border:1px solid #c6d4e7;border-radius:5px;text-align:center;}
QProgressBar::chunk {background:#377cda;} QCheckBox {spacing:8px;padding:8px;}
"""


def _table(model):
    table = QTableView()
    table.setModel(model)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setAlternatingRowColors(False)
    table.horizontalHeader().setStretchLastSection(True)
    table.verticalHeader().hide()
    return table


class MainWindow(QMainWindow):
    def __init__(self, auto_refresh=True):
        super().__init__()
        self._worker = None
        self._kind = ""
        self._close_requested = False
        self.backup = None
        self.setWindowTitle(f"OpenFoneRecover {__version__} — iOS utilities / experimental ERASE")
        self.resize(1220, 790)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        title = QLabel("OpenFoneRecover")
        title.setObjectName("hero")
        layout.addWidget(title)
        subtitle = QLabel("DEVICE CHECK  •  LOCAL FIRMWARE  •  EXPLICIT CONFIRMATION")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)
        self.tabs = QTabWidget()
        body=QHBoxLayout();sidebar=QVBoxLayout();body.addLayout(sidebar);body.addWidget(self.tabs,1);layout.addLayout(body,1)
        self.tabs.tabBar().hide()
        self.navigation={}
        for label,index in [('Home',0),('Detect device',1),('Firmware',4),('Activation',6),('Backups',2),('Compatibility',6),('Guidance',3),('About',5)]:
            button=QPushButton(label);button.setMinimumWidth(145);button.clicked.connect(lambda checked=False,i=index,name=label:self.open_services('compatibility' if name=='Compatibility' else 'activation') if i==6 else self.tabs.setCurrentIndex(i));sidebar.addWidget(button);self.navigation[label]=button
        sidebar.addStretch()
        self._devices_tab()
        self._backups_tab()
        self._planner_tab()
        from .firmware_gui import FirmwareView
        self.firmware_view = FirmwareView(self)
        self.tabs.addTab(self.firmware_view, "Device Recovery")
        self._capabilities_tab()
        from .services_gui import ServicesView
        self.services_view=ServicesView(self);self.tabs.addTab(self.services_view,"Activation & compatibility")
        from .no_backup_gui import NoBackupView
        self.no_backup_view = NoBackupView(self)
        self.tabs.insertTab(0, self.no_backup_view, "Home")
        self.tabs.setCurrentIndex(0)
        bottom = QHBoxLayout()
        self.status = QLabel("Ready — read-only by default; experimental ERASE requires separate confirmation")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        bottom.addWidget(self.status, 1)
        self.progress = QProgressBar()
        self.progress.setFixedWidth(180)
        self.progress.hide()
        bottom.addWidget(self.progress)
        self.cancel_button = QPushButton("Cancel operation")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_operation)
        bottom.addWidget(self.cancel_button)
        layout.addLayout(bottom)
        layout.addWidget(QLabel(f"v{__version__}  •  {platform.system()}  •  Local processing; no telemetry  •  No universal bypass"))
        if auto_refresh:
            self.refresh_devices()

    def open_services(self,kind):
        self.services_view.show_mode(kind);self.tabs.setCurrentWidget(self.services_view)

    def _devices_tab(self):
        page = QWidget()
        l = QVBoxLayout(page)
        l.addWidget(QLabel("USB presence ≠ trust, activation, access to data, or proof of ownership."))
        self.refresh_button = QPushButton("Refresh connected devices")
        self.refresh_button.clicked.connect(self.refresh_devices)
        l.addWidget(self.refresh_button)
        self.recovery_button = QPushButton("Read recovery / DFU information (query only)…")
        self.recovery_button.clicked.connect(self.refresh_recovery_info)
        l.addWidget(self.recovery_button)
        self.device_model = DeviceModel(self)
        self.device_table = _table(self.device_model)
        self.device_table.selectionModel().selectionChanged.connect(self._device_selected)
        l.addWidget(self.device_table, 1)
        self.device_detail = QPlainTextEdit()
        self.device_detail.setReadOnly(True)
        self.device_detail.setMaximumHeight(190)
        self.device_detail.setPlainText("No results yet. No demonstration devices are shown.")
        l.addWidget(self.device_detail)
        l.addWidget(QLabel("Windows generic detection uses present Apple USB interfaces. Detailed identity needs trusted upstream tools and working Apple drivers."))
        self.tabs.addTab(page, "Devices")

    def _backups_tab(self):
        page = QWidget()
        l = QVBoxLayout(page)
        l.addWidget(QLabel("Completed unencrypted local backups only. Export copies files to your PC; it does not restore an iPhone or undelete flash data."))
        self.choose_button = QPushButton("Choose existing backup folder…")
        self.choose_button.clicked.connect(self.choose_backup)
        l.addWidget(self.choose_button)
        self.backup_label = QLabel("No backup selected")
        self.backup_label.setTextFormat(Qt.TextFormat.PlainText)
        self.backup_label.setWordWrap(True)
        l.addWidget(self.backup_label)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search inventory: domain, path, file ID or record type")
        l.addWidget(self.search)
        self.inventory = InventoryModel(parent=self)
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.inventory)
        self.proxy.setFilterKeyColumn(-1)
        self.proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.search.textChanged.connect(self.proxy.setFilterFixedString)
        self.files_table = _table(self.proxy)
        l.addWidget(self.files_table, 1)
        self.export_button = QPushButton("Export selected file rows to a NEW folder…")
        self.export_button.clicked.connect(self.choose_export)
        self.export_button.setEnabled(False)
        l.addWidget(self.export_button)
        l.addWidget(QLabel("Output: <fileID>.bin + export-manifest.json (original names + checksums). Existing folders are never overwritten."))
        self.tabs.addTab(page, "Backups")

    def _planner_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Choose the symptom YOU see. USB/model information never diagnoses a lock. No device change is performed."))
        form = QFormLayout()
        self.plan_condition = QComboBox()
        for key, label in CONDITIONS.items():
            self.plan_condition.addItem(label, key)
        form.addRow("Visible condition", self.plan_condition)
        def choice():
            box = QComboBox()
            for label, value in (("Unknown / not confirmed", "unknown"), ("Yes", "yes"), ("No", "no")):
                box.addItem(label, value)
            return box
        self.plan_owner = choice()
        self.plan_backup = choice()
        self.plan_activated = choice()
        form.addRow("Owner / administrator authorized?", self.plan_owner)
        form.addRow("Usable existing backup confirmed?", self.plan_backup)
        form.addRow("Already activated? (offline-use context)", self.plan_activated)
        self.plan_priority = QComboBox()
        self.plan_priority.addItem("Preserve data first", "preserve-data")
        self.plan_priority.addItem("Assess restoring usability (NOT consent to erase)", "restore-usability")
        form.addRow("Priority", self.plan_priority)
        layout.addLayout(form)
        self.plan_button = QPushButton("Generate conditional guidance — NO unlock / repair operation")
        self.plan_button.clicked.connect(self.generate_plan)
        layout.addWidget(self.plan_button)
        self.plan_text = QPlainTextEdit()
        self.plan_text.setReadOnly(True)
        layout.addWidget(self.plan_text, 1)
        self.tabs.addTab(page, "Recovery Guidance")
        self.generate_plan()

    @Slot()
    def generate_plan(self):
        plan = build_plan(self.plan_condition.currentData(), owner=self.plan_owner.currentData(),
                          backup=self.plan_backup.currentData(), activated=self.plan_activated.currentData(),
                          priority=self.plan_priority.currentData())
        self.plan_text.setPlainText(format_plan(plan))

    @Slot()
    def refresh_recovery_info(self):
        self._start("recovery-mode query", lambda cancel, progress: scan_no_backup(cancel))

    def _capabilities_tab(self):
        page = QWidget()
        l = QVBoxLayout(page)
        text = QTextBrowser()
        text.setOpenExternalLinks(False)
        text.setPlainText("WHAT THIS VERSION DOES — AND DOES NOT DO\n\n" +
                          "\n\n".join(f"{key}\n  {value}" for key, value in CAPABILITIES.items()) +
                          "\n\nOFFICIAL OWNER RECOVERY\n" +
                          "Forgotten passcode: Apple recovery may erase device data.\nhttps://support.apple.com/en-us/118430\n\n" +
                          "Activation Lock: owner credentials, previous-owner removal or eligible Apple purchase-proof support.\nhttps://support.apple.com/en-us/108934\n\n" +
                          "Carrier lock: only the carrier can authorize an unlock.\nhttps://support.apple.com/en-us/109316\n\n" +
                          "MDM: contact the organization's administrator. No circumvention.\n\n" +
                          "ABOUT / LICENSES\nOriginal app source: MIT. No warranty.\n" +
                          "Uses Qt / PySide6 / Shiboken 6.10.3, Copyright The Qt Company Ltd. and contributors, under LGPLv3.\n" +
                          "Shared libraries are replaceable; modification and reverse engineering for debugging such modifications are permitted.\n" +
                          "See THIRD_PARTY_NOTICES.md, LICENSES and SOURCE-ACCESS.md in the Windows bundle for licenses, source and rebuilding instructions.\n" +
                          "No physical iPhone was tested. Windows-native CI evidence and installer status are recorded in GitHub Actions; see docs/WINDOWS-v0.8.md.")
        l.addWidget(text)
        self.tabs.addTab(page, "Capabilities & ownership recovery")

    def _busy(self, value):
        self.no_backup_view.setEnabled(not value)
        self.no_backup_view.scan.setEnabled(not value)
        self.firmware_view.busy(value)
        self.services_view.busy(value)
        self.refresh_button.setEnabled(not value)
        self.recovery_button.setEnabled(not value)
        self.choose_button.setEnabled(not value)
        self.export_button.setEnabled(not value and self.backup is not None)
        self.cancel_button.setEnabled(value and self._kind not in ("erase execution","activation retry"))
        self.progress.setVisible(value)
        if value:
            self.progress.setRange(0, 0)

    def _start(self, kind, work):
        if self._worker is not None:
            return False
        if kind in ("device refresh", "recovery-mode query", "no-backup scan", "firmware device check"):
            self.firmware_view.set_devices([]);self.services_view.set_devices([])  # discard stale observed targets/plans before refresh
            self.device_model.replace([]);self.device_detail.clear()
            self.no_backup_view._scan_details=''
            self.no_backup_view.details.clear()
            self.no_backup_view.summary.setText('Checking normal and Recovery interfaces; previous observations are no longer current.')
        self._kind = kind
        self.status.setText(f"Working: {kind}…")
        self._busy(True)
        worker = Worker(work, self)
        self._worker = worker  # retain until QThread.finished; never terminate it
        worker.completed.connect(self._receive)
        worker.failed.connect(self._failed)
        worker.progress.connect(self._progress)
        worker.finished.connect(self._finished)
        worker.start()
        return True

    @Slot()
    def refresh_devices(self):
        self._start("device refresh", lambda cancel, progress: scan_no_backup(cancel))

    @Slot()
    def choose_backup(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose folder containing Manifest.db")
        if folder:
            self.load_backup(folder)

    def load_backup(self, folder):
        def work(cancel, progress):
            check_cancel(cancel)
            backup = Backup(folder)
            records = backup.records(cancel=cancel)
            check_cancel(cancel)
            return backup, records
        return self._start("backup inventory", work)

    @Slot()
    def choose_export(self):
        selected = self.files_table.selectionModel().selectedRows()
        ids = [self.inventory.records[self.proxy.mapToSource(i).row()].file_id for i in selected]
        if not ids:
            self._show_error("Select at least one regular-file row first.")
            return
        # A directory-name save dialog permits a NEW path, unlike existing-directory chooser.
        folder, _ = QFileDialog.getSaveFileName(self, "Name a NEW export folder outside the backup and app install")
        if folder:
            self.export_ids(ids, folder)

    def export_ids(self, ids, folder):
        backup = self.backup
        if backup is None:
            return False
        return self._start("selected file export", lambda cancel, progress:
                           backup.export(ids, folder, cancel=cancel, progress=progress))

    @Slot(object)
    def _receive(self, result):
        if self._kind in ("device refresh","recovery-mode query","no-backup scan","firmware device check"):
            if self._worker is not None and self._worker.cancel.is_set():
                self.status.setText('Device scan cancelled; partial observations discarded.')
                self.no_backup_view.summary.setText('Scan cancelled. No current device observations; refresh to check again.')
                return
            self.no_backup_view.receive(result)
            self.firmware_view.receive_devices(result)
            self.services_view.set_devices(result['normal_usb'].get('devices',[]))
            self.device_model.replace(scan_rows(result));self.device_table.resizeColumnsToContents()
            self.device_detail.setPlainText(scan_details(result));self.status.setText(scan_summary(result))
        elif self._kind.startswith("activation "):
            self.services_view.receive(self._kind,result)
        elif self._kind == "erase preparation":
            self.firmware_view.receive_backend(result)
        elif self._kind == "erase execution":
            self.firmware_view.receive_execution(result)
        elif self._kind == "firmware preflight":
            self.firmware_view.receive(result)
        elif self._kind == "firmware binding recheck":
            self.firmware_view.receive_recheck(result)
        elif self._kind == "backup inventory":
            self.backup, records = result
            self.inventory.replace(records)
            self.files_table.resizeColumnsToContents()
            self.files_table.setColumnWidth(2, 400)
            self.backup_label.setText(f"{self.backup.root}\n{len(records)} records • Source: unencrypted Manifest.db backup • Snapshot: {self.backup.status.get('SnapshotState', 'unknown')}")
            self.status.setText(f"Inventory ready: {len(records)} records. No source files modified.")
        elif self._kind == "selected file export":
            self.status.setText(f"Export complete: {len(result)} files. See export-manifest.json in your chosen folder.")

    @Slot(str)
    def _failed(self, message):
        if self._kind in ("device refresh","recovery-mode query","no-backup scan","firmware device check"):
            self.no_backup_view.summary.setText('Device scan did not complete. No current observations; refresh to check again.')
        if self._kind.startswith("activation "):self.services_view.invalidate()
        if self._kind.startswith(("firmware","erase")):
            self.firmware_view.invalidate()
        self.status.setText("Operation did not complete: " + message)
        if not self._close_requested:
            self._show_error(message)

    def _show_error(self, message):
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("OpenFoneRecover — operation not completed")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(message)
        box.exec()

    @Slot(object, object)
    def _progress(self, done, total):
        if isinstance(done,str):
            self.status.setText(done);(self.services_view.output if self._kind.startswith("activation ") else self.firmware_view.output).appendPlainText(done);return
        # Qt progress bars use signed 32-bit ints; IPSWs may be many gigabytes.
        scale = 10000 if total > 2147483647 else total
        value = min(scale, done * scale // total) if total else 0
        self.progress.setRange(0, scale)
        self.progress.setValue(value)

    @Slot()
    def _finished(self):
        worker = self._worker
        self._worker = None
        self._busy(False)
        if worker is not None:
            worker.deleteLater()
        if self._close_requested:
            self.close()
        else:self.firmware_view.after_idle()

    @Slot()
    def cancel_operation(self):
        if self._worker:
            if self._kind in ("erase execution","activation retry"):
                self.status.setText("Device operation active/revalidating: no automatic cancel or kill. Keep power/USB connected and wait.");return
            self._worker.cancel.set()
            self.cancel_button.setEnabled(False)
            self.status.setText("Cancellation requested; waiting safely for the worker. Partial export output may remain.")

    @Slot()
    def _device_selected(self):
        selected = self.device_table.selectionModel().selectedRows()
        if selected:
            row = self.device_model.devices[selected[0].row()]
            self.device_detail.setPlainText(device_summary(row) + "\n\nExposed metadata (minimized/redacted):\n" + json.dumps(row.get("metadata", {}), ensure_ascii=True, indent=2))

    def closeEvent(self, event):
        if self._worker is not None and self._worker.isRunning():
            self._close_requested = True
            self.cancel_operation()
            event.ignore()  # never destroy a live QThread or abruptly stop a copy
        else:
            event.accept()


def run() -> int:
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("OpenFoneRecover")
    app.setApplicationVersion(__version__)
    window = MainWindow()
    window.show()
    return app.exec()
