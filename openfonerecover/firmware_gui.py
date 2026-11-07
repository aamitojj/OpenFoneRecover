"""Device Recovery view: all IO is delegated to the host's cancellable worker."""
from __future__ import annotations
import json
from pathlib import Path
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QFormLayout, QLineEdit,
    QLabel, QPushButton, QComboBox, QPlainTextEdit, QFileDialog)
from PySide6.QtCore import Qt
from .firmware import (DeviceIdentity, number, inspect_ipsw, prepare_recovery,
                       validate_prepared, EXECUTION_BLOCKERS, SOURCES)

class FirmwareView(QWidget):
    def __init__(self, host):
        super().__init__(host)
        self.host = host; self.revision = 0; self.plan = None
        layout = QVBoxLayout(self)
        notice = QLabel('Device Recovery — LOCAL inspection/preflight only. Firmware must match exact device/board AND receive Apple authorization. No restore is executed.')
        notice.setWordWrap(True); layout.addWidget(notice)
        form = QFormLayout()
        self.path = QLineEdit(); self.path.setReadOnly(True)
        form.addRow('Selected local IPSW', self.path)
        self.choose = QPushButton('Choose local firmware (.ipsw / ZIP)…')
        self.choose.clicked.connect(self.choose_file); form.addRow(self.choose)
        self.target = QComboBox(); self.target.addItem('Manual / unknown identity — NOT observed', None)
        form.addRow('Target observation (point-in-time)', self.target)
        self.product = QLineEdit(); self.board = QLineEdit(); self.chip = QLineEdit(); self.board_id = QLineEdit()
        for label, field in [('Manual ProductType',self.product),('Manual hardware model',self.board),('Manual ApChipID (decimal / 0x hex)',self.chip),('Manual ApBoardID (decimal / 0x hex)',self.board_id)]:
            form.addRow(label, field); field.textChanged.connect(self.invalidate)
        self.preference = QComboBox(); self.preference.addItem('Keep My Data — preference, NOT guarantee','keep'); self.preference.addItem('Erase Device — NOT consent to execute','erase')
        self.backup = QComboBox()
        for label,value in [('Unknown / not confirmed','unknown'),('Usable backup confirmed','yes'),('No usable backup','no')]: self.backup.addItem(label,value)
        form.addRow('Data preference',self.preference);form.addRow('Backup status (user-described)',self.backup)
        layout.addLayout(form)
        self.target.currentIndexChanged.connect(self.target_changed)
        self.preference.currentIndexChanged.connect(self.invalidate);self.backup.currentIndexChanged.connect(self.invalidate)
        self.path.textChanged.connect(self.invalidate)
        self.inspect_button = QPushButton('Inspect + hash + prepare LOCAL preflight (no device action)')
        self.inspect_button.clicked.connect(self.prepare);layout.addWidget(self.inspect_button)
        self.recheck_button = QPushButton('Recheck prepared file binding (rehash; still NO execution)')
        self.recheck_button.clicked.connect(self.recheck);self.recheck_button.setEnabled(False);layout.addWidget(self.recheck_button)
        blocked = QLabel('EXECUTION BLOCKED in v0.5. Selecting Erase is not consent. A future executor requires separate device/firmware-specific irreversible-loss confirmation, even with no backup. Activation Lock may remain.')
        blocked.setWordWrap(True);layout.addWidget(blocked)
        self.output = QPlainTextEdit();self.output.setReadOnly(True)
        self.output.setPlainText('\n'.join(EXECUTION_BLOCKERS)+'\n\nSources:\n'+'\n'.join(SOURCES));layout.addWidget(self.output,1)

    def invalidate(self, *args):
        self.revision += 1;self.plan = None;self.recheck_button.setEnabled(False)
        self.output.setPlainText('INCOMPLETE — inputs changed. Previous plan/any future consent invalidated. Run local inspection/preflight again. No device action performed.')

    def target_changed(self, *args):
        manual = self.target.currentData() is None
        for widget in (self.product,self.board,self.chip,self.board_id):widget.setEnabled(manual)
        self.invalidate()

    def set_devices(self, devices):
        self.target.blockSignals(True);self.target.clear();self.target.addItem('Manual / unknown identity — NOT observed',None)
        for i, row in enumerate(devices):
            if row.get('backend') == 'libimobiledevice' and row.get('product_type'):
                try:
                    value = DeviceIdentity(product_type=row['product_type'],current_version=row.get('ios_version',''),source='observed-libimobiledevice',identifier=row.get('identifier',''),identifier_kind='UDID')
                except ValueError:continue
                self.target.addItem(f'Observed #{i+1}: {value.product_type} — board/chip unavailable',value)
        self.target.blockSignals(False);self.target_changed()

    def add_recovery(self, observation):
        try:
            value = DeviceIdentity(product_type=observation.get('product_type',''), hardware_model=observation.get('hardware_model',''),
                chip_id=int(observation['chip_id'],16) if observation.get('chip_id') else None,
                board_id=int(observation['board_id'],16) if observation.get('board_id') else None,
                source='observed-libirecovery',identifier=observation.get('ecid',''),identifier_kind='ECID')
        except (TypeError,ValueError):return
        self.target.addItem('Observed recovery query: '+(value.product_type or 'model unavailable')+' — not a lock diagnosis',value)
        self.invalidate()

    def choose_file(self):
        name,_ = QFileDialog.getOpenFileName(self,'Choose local firmware — no download/restore','','Firmware (*.ipsw *.zip);;All files (*)')
        if name:self.path.setText(name)

    def busy(self,value):
        self.choose.setEnabled(not value);self.inspect_button.setEnabled(not value)
        self.recheck_button.setEnabled(not value and self.plan is not None)

    def prepare(self):
        if not self.path.text():
            self.host._show_error('Choose a local firmware file first. No device action performed.');return False
        try:
            target = self.target.currentData()
            if target is None:
                target = DeviceIdentity(self.product.text().strip(),self.board.text().strip(),number(self.chip.text().strip(),True),number(self.board_id.text().strip(),True))
        except ValueError as exc:
            self.host._show_error(str(exc));return False
        self.invalidate();revision=self.revision
        path=self.path.text();preference=self.preference.currentData();backup=self.backup.currentData()
        def work(cancel,progress):
            report=inspect_ipsw(path,cancel,progress)
            return revision, prepare_recovery(report,target,preference,backup)
        return self.host._start('firmware preflight',work)

    def receive(self,result):
        revision,plan=result
        if revision != self.revision:
            self.host.status.setText('Firmware inputs changed during work; stale result discarded.');return
        self.plan=plan;self.output.setPlainText(plan.compatibility+' / execution BLOCKED / signing UNKNOWN\nLOCAL METADATA ONLY — no restore performed\n\n'+json.dumps(plan.summary(),indent=2,ensure_ascii=True))
        self.host.status.setText('Device Recovery: '+plan.compatibility+' / execution BLOCKED / Apple signing UNKNOWN')

    def recheck(self):
        if self.plan is None:return False
        plan=self.plan;revision=self.revision
        return self.host._start('firmware binding recheck',lambda cancel,progress:(revision,validate_prepared(plan,cancel,progress)))

    def receive_recheck(self,result):
        revision,report=result
        if revision != self.revision:
            self.host.status.setText('Recheck discarded after input/device change.');return
        self.host.status.setText('Firmware binding unchanged at check; execution BLOCKED, device freshness/signing UNKNOWN')
        self.output.appendPlainText('\nFILE RECHECK\n'+json.dumps(report,indent=2))
