from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QPlainTextEdit,QFormLayout
from .device_details import device_summary
from .planner import CONDITIONS,build_plan,format_plan
from .no_backup import scan_no_backup

class NoBackupView(QWidget):
    def __init__(self,host):
        super().__init__(host);self.host=host
        layout=QVBoxLayout(self)
        hero=QLabel('NO BACKUP RECOVERY');hero.setObjectName('hero');layout.addWidget(hero)
        subtitle=QLabel('Detect • Understand • Prepare\nA backup is NOT required to scan or inspect firmware. This does not unlock protected data.');subtitle.setWordWrap(True);layout.addWidget(subtitle)
        self.scan=QPushButton('◉  One-click read-only device scan');self.scan.setObjectName('primary');self.scan.setAccessibleName('One-click read-only device scan');self.scan.clicked.connect(self.start_scan);layout.addWidget(self.scan)
        self.summary=QLabel('No scan yet. No demonstration devices.');self.summary.setWordWrap(True);self.summary.setTextFormat(Qt.PlainText);layout.addWidget(self.summary)
        form=QFormLayout();self.symptom=QComboBox()
        for key,label in CONDITIONS.items():self.symptom.addItem(label,key)
        self.preference=QComboBox();self.preference.addItem('Keep My Data — preference, NOT guarantee','keep');self.preference.addItem('Erase Device — NOT execution consent','erase')
        form.addRow('Symptom YOU see',self.symptom);form.addRow('Data preference',self.preference);layout.addLayout(form)
        warning=QLabel('NO BACKUP WARNING: erasing may permanently destroy the only copy of your data. Detection and preflight do not repair hardware, bypass locks or recover encrypted original data. Scan/guidance never erase. Separate experimental ERASE session is available in Device Recovery only after explicit confirmation; current native tools required.');warning.setWordWrap(True);warning.setObjectName('warning');layout.addWidget(warning)
        row=QHBoxLayout();guide=QPushButton('Prepare condition-specific guidance');guide.clicked.connect(self.guidance);row.addWidget(guide)
        firmware=QPushButton('Inspect local firmware / Device Recovery →');firmware.clicked.connect(self.open_firmware);row.addWidget(firmware);layout.addLayout(row)
        self.details=QPlainTextEdit();self.details.setReadOnly(True);layout.addWidget(self.details,1)
        self.guidance()
    def start_scan(self):return self.host._start('no-backup scan',lambda cancel,progress:scan_no_backup(cancel))
    def receive(self,result):
        normal=result['normal_usb'];recovery=result['recovery_query'];rows=normal.get('devices',[])
        self.summary.setText('USB/native: '+normal['status']+' • '+str(len(rows))+' interface/identity rows (not a phone count)\nRecovery query: '+recovery['status']+' • lock/trust/data access UNKNOWN')
        self.details.setPlainText(result['notice']+'\n\n'+normal.get('detail','')+'\n\n'+'\n\n'.join(device_summary(r) for r in rows))
        observation=recovery.get('observation')
        if observation:self.details.appendPlainText('\nSeparate recovery observation: '+observation['mode']+' / '+(observation.get('product_type') or 'model unknown')+'\nNot associated with normal USB rows; identifiers not displayed here.')
        self.host.device_model.replace(rows);self.host.firmware_view.set_devices(rows);self.host.services_view.set_devices(rows)
        if observation:self.host.firmware_view.add_recovery(observation)
        self.host.status.setText('Read-only scan completed — no backup, pairing, mode switch, erase or repair performed')
    def guidance(self):
        priority='preserve-data' if self.preference.currentData()=='keep' else 'restore-usability'
        plan=build_plan(self.symptom.currentData(),backup='no',priority=priority)
        self.details.setPlainText('NO BACKUP • preference only • ownership not assumed\n'+format_plan(plan))
    def open_firmware(self):
        view=self.host.firmware_view
        view.preference.setCurrentIndex(view.preference.findData(self.preference.currentData()))
        view.backup.setCurrentIndex(view.backup.findData('no'))
        self.host.tabs.setCurrentWidget(view)
