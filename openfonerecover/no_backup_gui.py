from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QPlainTextEdit,QFormLayout,QGridLayout
from .device_details import device_summary
from .planner import CONDITIONS,build_plan,format_plan
from .no_backup import scan_no_backup

class NoBackupView(QWidget):
    def __init__(self,host):
        super().__init__(host);self.host=host
        layout=QVBoxLayout(self)
        hero=QLabel('What would you like to do?');hero.setObjectName('hero');layout.addWidget(hero)
        subtitle=QLabel('Simple steps. Real device information. No backup required for detection or firmware checks.');subtitle.setWordWrap(True);layout.addWidget(subtitle)
        self.scan=QPushButton('Detect Device\nRead USB + Recovery status — no changes');self.scan.setObjectName('primary');self.scan.setAccessibleName('One-click read-only device scan');self.scan.clicked.connect(self.start_scan);layout.addWidget(self.scan)
        cards=QGridLayout();self.cards={}
        for index,(name,subtitle,color,action) in enumerate([
            ('Install / Downgrade Firmware','Choose your local IPSW • check • confirm erase','#3b71d9',self.open_firmware),
            ('Activation','Read status or consent to standard Apple activation','#6a50bf',lambda:self.host.open_services('activation')),
            ('Backups','Inspect and export files from an existing local backup','#218678',lambda:self.host.tabs.setCurrentIndex(2)),
            ('Compatibility','Check documented jailbreak support — checker only','#b06d22',lambda:self.host.open_services('compatibility'))]):
            button=QPushButton(name+'\n'+subtitle);button.setMinimumHeight(102);button.setStyleSheet('QPushButton {background:'+color+';color:white;font-size:16px;font-weight:600;text-align:left;padding:22px;border-radius:15px;border-bottom:4px solid #d4ddec;}');button.clicked.connect(action);cards.addWidget(button,index//2,index%2);self.cards[name]=button
        layout.addLayout(cards)
        self.summary=QLabel('No scan yet. No demonstration devices.');self.summary.setWordWrap(True);self.summary.setTextFormat(Qt.PlainText);layout.addWidget(self.summary)
        self.guidance_controls=QWidget();form=QFormLayout(self.guidance_controls);self.symptom=QComboBox()
        for key,label in CONDITIONS.items():self.symptom.addItem(label,key)
        self.preference=QComboBox();self.preference.addItem('Keep My Data — preference, NOT guarantee','keep');self.preference.addItem('Erase Device — NOT execution consent','erase')
        form.addRow('Symptom YOU see',self.symptom);form.addRow('Data preference',self.preference);layout.addWidget(self.guidance_controls)
        warning=QLabel('Before you erase: without a usable backup, installation may destroy your only copy of the data. Detection and preflight do not repair hardware, bypass locks or recover encrypted original data. Scan/guidance never erase. Separate experimental ERASE session is available in Device Recovery only after explicit confirmation; current native tools required.');warning.setWordWrap(True);warning.setObjectName('warning');layout.addWidget(warning)
        row=QHBoxLayout();guide=QPushButton('Prepare condition-specific guidance');guide.clicked.connect(self.guidance);row.addWidget(guide)
        firmware=QPushButton('Inspect local firmware / Device Recovery →');firmware.clicked.connect(self.open_firmware);row.addWidget(firmware);layout.addLayout(row)
        self.details=QPlainTextEdit();self.details.setReadOnly(True);layout.addWidget(self.details,1)
        self.details.hide();self.guidance_controls.hide();guide.hide();firmware.hide()
        advanced=QPushButton('Connection / condition details');advanced.clicked.connect(lambda:(self.details.setVisible(not self.details.isVisible()),self.guidance_controls.setVisible(self.details.isVisible())));layout.addWidget(advanced)
        self.symptom.currentIndexChanged.connect(self.guidance)
        self.preference.currentIndexChanged.connect(self.guidance)
        self.guidance()
    def start_scan(self):return self.host._start('no-backup scan',lambda cancel,progress:scan_no_backup(cancel))
    def receive(self,result):
        normal=result['normal_usb'];recovery=result['recovery_query'];rows=normal.get('devices',[])
        self.summary.setText('Device check: '+normal['status']+' • '+str(len(rows))+' interface/identity rows (not a phone count)\nRecovery query: '+recovery['status']+' • lock/trust/data access UNKNOWN')
        self.details.setPlainText(result['notice']+'\n\n'+normal.get('detail','')+'\n\n'+'\n\n'.join(device_summary(r) for r in rows))
        observation=recovery.get('observation')
        if observation:self.details.appendPlainText('\nSeparate recovery observation: '+observation['mode']+' / '+(observation.get('product_type') or 'model unknown')+'\nNot associated with normal USB rows; identifiers not displayed here.')
        self.host.device_model.replace(rows);self.host.firmware_view.set_devices(rows);self.host.services_view.set_devices(rows)
        if observation:self.host.firmware_view.add_recovery(observation)
        if not rows and not observation:
            from .connection_help import connection_help
            help=connection_help(normal.get('status',''),normal.get('pnp',{}).get('status',''),recovery.get('status',''));self.summary.setText(help['summary']+' ('+normal.get('status','unknown')+')');self.details.setPlainText('\n\n'.join(help['steps'])+'\n\n'+'\n'.join(help['sources']));self.details.show()
        self.host.status.setText('Read-only scan completed — no backup, pairing, mode switch, erase or repair performed')
    def guidance(self,*args):
        priority='preserve-data' if self.preference.currentData()=='keep' else 'restore-usability'
        plan=build_plan(self.symptom.currentData(),backup='no',priority=priority)
        self.details.setPlainText('NO BACKUP • preference only • ownership not assumed\nData preference: '+self.preference.currentText()+' — NOT execution consent\n'+format_plan(plan))
    def open_firmware(self):
        view=self.host.firmware_view
        if self.preference.currentData()=='erase':view.preference.setCurrentIndex(view.preference.findData('erase'))
        self.host.tabs.setCurrentWidget(view)
