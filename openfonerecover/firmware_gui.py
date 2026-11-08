"""Simple firmware wizard. Non-destructive checks automate; changing device requires consent."""
from __future__ import annotations
import json
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QFormLayout,QHBoxLayout,QLineEdit,QLabel,QPushButton,QComboBox,QPlainTextEdit,QFileDialog,QInputDialog,QCheckBox,QGroupBox,QScrollArea,QMessageBox)
from .firmware import DeviceIdentity,number,inspect_ipsw,prepare_recovery,validate_prepared,EXECUTION_BLOCKERS,SOURCES
from .restore import prepare_erase,consent_for,confirmation_text,execute_erase,gui_consent_for,binding as erase_binding
from .downgrade import prepare_downgrade
from .normal_recovery import NormalSession,prepare_normal,normal_consent,normal_phrase,execute_normal,normal_gui_consent,binding as normal_binding
from .no_backup import scan_no_backup,scan_summary,scan_details
from .device_details import friendly_model
class FirmwareView(QWidget):
    def __init__(self,host):
        super().__init__(host);self.host=host;self.revision=0;self.plan=None;self.erase_session=None;self.current_observation=None;self.normal_targets={};self._auto_pending=False;self._backend_pending=False;self._confirming=False
        outer=QVBoxLayout(self);scroller=QScrollArea();scroller.setWidgetResizable(True);content=QWidget();scroller.setWidget(content);outer.addWidget(scroller);layout=QVBoxLayout(content);title=QLabel('Install / Downgrade Firmware');title.setObjectName('hero');layout.addWidget(title)
        banner=QLabel('ERASE installation • all data can be lost. Apple must authorize the exact stock firmware. No account-lock removal or unsigned firmware. Installation normally includes a backend reboot; successful normal boot is not guaranteed.');banner.setObjectName('warning');banner.setWordWrap(True);layout.addWidget(banner)
        form=QFormLayout();self.operation_mode=QComboBox();self.operation_mode.addItem('Install / reinstall signed firmware','erase');self.operation_mode.addItem('Downgrade to older signed firmware — erases data','downgrade');form.addRow('What do you want to do?',self.operation_mode)
        self.path=QLineEdit();self.path.setReadOnly(True);self.path.setPlaceholderText('Choose a local .ipsw file — never downloaded automatically');form.addRow('1  Firmware',self.path)
        self.choose=QPushButton('Choose Firmware (.ipsw)…');self.choose.setObjectName('primary');self.choose.clicked.connect(self.choose_file);form.addRow(self.choose)
        self.target=QComboBox();self.target.addItem('Check Device to find an actual target',None);form.addRow('2  Device',self.target)
        self.detect_button=QPushButton('Check Device — read-only');self.detect_button.clicked.connect(self.check_devices);form.addRow(self.detect_button);layout.addLayout(form)
        self.erase_choice=QCheckBox('Use ERASE workflow. I understand installation can destroy all data; final confirmation is still required.');layout.addWidget(self.erase_choice)
        self.summary=QLabel('Choose firmware and Check Device. These steps never enter Recovery, install or erase.');self.summary.setWordWrap(True);self.summary.setTextFormat(Qt.PlainText);layout.addWidget(self.summary)
        self.execute_button=QPushButton('3  Confirm erase  →  4  Install firmware…');self.execute_button.setObjectName('primary');self.execute_button.setEnabled(False);self.execute_button.clicked.connect(self.confirm_erase);layout.addWidget(self.execute_button)
        self.details_toggle=QPushButton('Advanced details / manual inspection');self.details_toggle.setCheckable(True);layout.addWidget(self.details_toggle)
        self.advanced=QWidget();advanced=QVBoxLayout(self.advanced);fields=QFormLayout();self.product=QLineEdit();self.board=QLineEdit();self.chip=QLineEdit();self.board_id=QLineEdit()
        for label,field in [('Manual ProductType (not observed)',self.product),('Manual hardware model',self.board),('Manual chip ID',self.chip),('Manual board ID',self.board_id)]:fields.addRow(label,field)
        self.preference=QComboBox();self.preference.addItem('Inspect only / Keep preference — preserving update unavailable','keep');self.preference.addItem('ERASE installation — NOT final consent','erase');fields.addRow('Data workflow',self.preference)
        self.backup=QComboBox()
        for label,value in [('Unknown / not confirmed','unknown'),('Usable backup confirmed','yes'),('No usable backup','no')]:self.backup.addItem(label,value)
        fields.addRow('Backup status',self.backup);self.current_ios=QLineEdit();self.current_ios.setPlaceholderText('Manual current iOS is unverified; Recovery may not expose it');fields.addRow('Manual current iOS',self.current_ios);advanced.addLayout(fields)
        self.inspect_button=QPushButton('Recheck firmware metadata + SHA256');self.inspect_button.clicked.connect(self.prepare);advanced.addWidget(self.inspect_button)
        self.recheck_button=QPushButton('Revalidate prepared file');self.recheck_button.clicked.connect(self.recheck);self.recheck_button.setEnabled(False);advanced.addWidget(self.recheck_button)
        self.backend_button=QPushButton('Check execution prerequisites (never install)');self.backend_button.clicked.connect(self.prepare_backend);self.backend_button.setEnabled(False);advanced.addWidget(self.backend_button)
        self.output=QPlainTextEdit();self.output.setReadOnly(True);self.output.document().setMaximumBlockCount(500);advanced.addWidget(self.output)
        layout.addWidget(self.advanced,1);self.advanced.hide();self.details_toggle.toggled.connect(self.advanced.setVisible);layout.addStretch()
        self._timer=QTimer(self);self._timer.setSingleShot(True);self._timer.timeout.connect(self.after_idle)
        for widget in (self.operation_mode,self.preference,self.backup):widget.currentIndexChanged.connect(lambda *args:self.invalidate(auto=True))
        self.target.currentIndexChanged.connect(self.target_changed)
        self.path.textChanged.connect(lambda *args:self.invalidate(auto=True))
        for field in (self.product,self.board,self.chip,self.board_id,self.current_ios):field.textChanged.connect(lambda *args:self.invalidate(auto=False))
        self.erase_choice.toggled.connect(self.choose_erase);self.preference.currentIndexChanged.connect(self.sync_erase)
    def choose_erase(self,checked):self.preference.setCurrentIndex(self.preference.findData('erase' if checked else 'keep'))
    def sync_erase(self,*args):
        self.erase_choice.blockSignals(True);self.erase_choice.setChecked(self.preference.currentData()=='erase');self.erase_choice.blockSignals(False)
    def invalidate(self,*args,auto=False):
        self.revision+=1;self.plan=None;self.erase_session=None;self._backend_pending=False;self.execute_button.setEnabled(False);self.backend_button.setEnabled(False);self.recheck_button.setEnabled(False)
        self.summary.setText('Inputs changed. Previous preparation/confirmation discarded. Checking is read-only; Apple authorization remains pending.');self.output.setPlainText('INCOMPLETE — inputs changed; previous plan/consent invalidated. No device action performed.')
        self._timer.stop();self._auto_pending=bool(self.path.text()) and auto
        if self._auto_pending:self._timer.start(250)
    def target_changed(self,*args):
        manual=self.target.currentData() is None
        for field in (self.product,self.board,self.chip,self.board_id):field.setEnabled(manual)
        self.invalidate(auto=self.target.currentData() is not None)
    def after_idle(self):
        if self.host._worker is not None:return
        if self._auto_pending:self._auto_pending=False;self.prepare();return
        if self._backend_pending:self._backend_pending=False;self.prepare_backend()
    def set_devices(self,devices):
        self.normal_targets={};self.target.blockSignals(True);self.target.clear();self.target.addItem('Choose an observed target / manual inspection only',None)
        for row in devices:
            if row.get('backend')!='libimobiledevice' or not row.get('product_type'):continue
            try:
                complete=all(row.get(k) is not None for k in ('ecid','chip_id','board_id')) and row.get('hardware_model')
                value=DeviceIdentity(row['product_type'],row.get('hardware_model','') if complete else '',row.get('chip_id') if complete else None,row.get('board_id') if complete else None,row.get('ios_version',''),'observed-libimobiledevice',hex(row['ecid']) if complete else row.get('identifier',''),'ECID' if complete else 'UDID')
            except (TypeError,ValueError):continue
            if complete:self.normal_targets[value.identifier]=row.get('identifier','')
            self.target.addItem('Observation '+str(self.target.count())+': '+friendly_model(row['product_type'])+' — normal mode'+(' (exact hardware exposed)' if complete else ' (hardware incomplete; manual Recovery needed)'),value)
        if self.target.count()==2:self.target.setCurrentIndex(1)
        self.target.blockSignals(False);self.target_changed()
    def add_recovery(self,observation):
        try:value=DeviceIdentity(observation.get('product_type',''),observation.get('hardware_model',''),int(observation['chip_id'],16) if observation.get('chip_id') else None,int(observation['board_id'],16) if observation.get('board_id') else None,source='observed-libirecovery',identifier=observation.get('ecid',''),identifier_kind='ECID')
        except (ValueError,TypeError):return
        self.target.addItem('Observation '+str(self.target.count())+': '+friendly_model(value.product_type)+' — '+observation.get('mode','recovery'),value)
        self.target.setCurrentIndex(1 if self.target.count()==2 else 0);self.invalidate(auto=self.target.currentData() is not None)
    def check_devices(self):return self.host._start('firmware device check',lambda cancel,progress:scan_no_backup(cancel))
    def receive_devices(self,result):
        normal=result['normal_usb'];recovery=result['recovery_query'];self.set_devices(normal.get('devices',[]))
        if recovery.get('observation'):self.add_recovery(recovery['observation'])
        self.output.setPlainText(scan_details(result))
        if self.target.count()==1:
            self.summary.setText(scan_summary(result)+'\nCheck whether Apple Devices sees the phone in Recovery; Windows USB candidates alone cannot authorize installation.')
        elif self.target.count()>2:self.summary.setText(scan_summary(result)+'\nSeveral observations found. Choose the intended actual device; no association guessed.')
        else:self.summary.setText(scan_summary(result)+'\nFirmware checks start automatically once a local file is selected. No mode change or erase performed.')
    def choose_file(self):
        name,_=QFileDialog.getOpenFileName(self,'Choose local stock firmware','','Firmware (*.ipsw *.zip);;All files (*)')
        if name:self.path.setText(name)
    def busy(self,value):
        for widget in (self.operation_mode,self.target,self.preference,self.backup,self.product,self.board,self.chip,self.board_id,self.current_ios,self.choose,self.inspect_button,self.detect_button,self.erase_choice):widget.setEnabled(not value)
        if not value and self.target.currentData() is not None:
            for field in (self.product,self.board,self.chip,self.board_id):field.setEnabled(False)
        self.backend_button.setEnabled(not value and self.plan is not None and self.plan.preference=='erase' and self.plan.compatibility=='LOCAL_METADATA_MATCH_ONLY')
        self.execute_button.setEnabled(not value and self.erase_session is not None and not self.erase_session.consumed);self.recheck_button.setEnabled(not value and self.plan is not None)
    def prepare(self):
        if not self.path.text():self.host._show_error('Choose a local firmware file first. No action performed.');return False
        try:target=self.target.currentData() or DeviceIdentity(self.product.text().strip(),self.board.text().strip(),number(self.chip.text().strip(),True),number(self.board_id.text().strip(),True))
        except ValueError as exc:self.host._show_error(str(exc));return False
        self._timer.stop();self._auto_pending=False;self.plan=None;self.erase_session=None;revision=self.revision;path=self.path.text();preference=self.preference.currentData();backup=self.backup.currentData()
        return self.host._start('firmware preflight',lambda cancel,progress:(revision,prepare_recovery(inspect_ipsw(path,cancel,progress),target,preference,backup)))
    def receive(self,result):
        revision,plan=result
        if revision!=self.revision:self.host.status.setText('Inputs changed; stale firmware result discarded.');return
        self.plan=plan;self.output.setPlainText(json.dumps(plan.summary(),indent=2));target=plan.target
        lines=['Firmware: iOS '+plan.firmware.product_version+' • build '+plan.firmware.build_version,'Device: '+friendly_model(target.product_type),'Local check: '+plan.compatibility.replace('_',' ').lower(),'Apple signing/authenticity: UNKNOWN until native authorization.']
        if plan.preference!='erase':lines.append('Inspect-only / Keep selected. Preserving update is unavailable. Explicitly choose ERASE to prepare installation.')
        elif plan.compatibility!='LOCAL_METADATA_MATCH_ONLY':lines.append('Not ready: exact observed product/board/chip and one matching erase identity required. No device action performed. If normal information is incomplete, use official manual Recovery: https://support.apple.com/en-us/118106')
        else:lines.append('Local hardware claims match. Checking fresh target and native tools; no installation yet.');self._backend_pending=True
        self.summary.setText('\n'.join(lines));self.host.status.setText('Firmware inspected — no install or erase performed')
    def recheck(self):
        if self.plan is None:return False
        plan=self.plan;revision=self.revision
        return self.host._start('firmware binding recheck',lambda cancel,progress:(revision,validate_prepared(plan,cancel,progress)))
    def receive_recheck(self,result):
        revision,report=result
        if revision==self.revision:self.output.appendPlainText(json.dumps(report,indent=2));self.host.status.setText('Firmware binding unchanged at check; no install performed')
    def prepare_backend(self):
        if self.plan is None:return False
        self.erase_session=None;self.execute_button.setEnabled(False);plan=self.plan;revision=self.revision;downgrade=self.operation_mode.currentData()=='downgrade';current=self.current_ios.text().strip()
        def work(cancel,progress):
            if plan.target.source=='observed-libimobiledevice' and plan.target.identifier in self.normal_targets:session=prepare_normal(plan,self.normal_targets[plan.target.identifier],'downgrade-erase' if downgrade else 'erase-restore',cancel)
            else:session=prepare_downgrade(plan,current,'user-entered' if current else 'unknown',cancel,evidence=self.current_observation) if downgrade else prepare_erase(plan,cancel)
            return revision,session
        return self.host._start('erase preparation',work)
    def receive_backend(self,result):
        revision,session=result
        if revision!=self.revision:return
        self.erase_session=session;self.plan=session.plan
        transition='The selected normal-mode phone will enter Recovery ONLY after entry+erase consent. Trust session may be requested.' if isinstance(session,NormalSession) else 'Exact Recovery/DFU identity freshly checked.'
        version_line=('Current observed iOS '+session.observation.version if isinstance(session,NormalSession) else 'Current iOS UNKNOWN unless separately observed; manual values remain unverified')+' → selected '+session.plan.firmware.product_version
        self.summary.setText('Ready for your separate confirmation — NOT installed.\n'+version_line+'\n'+transition+'\n'+friendly_model(session.plan.target.product_type)+' • build '+session.plan.firmware.build_version+'\nApple authorization remains pending; data loss irreversible; Activation Lock may remain.')
        self.output.appendPlainText('BACKEND PREPARED: '+session.backend.version);self.host.status.setText('Review target and firmware, then Confirm erase / Install')
    def ask_erase(self,text):
        box=QMessageBox(self);box.setWindowTitle('Erase device data and install firmware?')
        box.setIcon(QMessageBox.Warning);box.setTextFormat(Qt.PlainText);box.setText(text)
        proceed=box.addButton('Erase and proceed',QMessageBox.DestructiveRole)
        cancel=box.addButton('Cancel',QMessageBox.RejectRole)
        box.setDefaultButton(cancel);box.setEscapeButton(cancel);box.exec()
        return box.clickedButton() is proceed
    def confirm_erase(self):
        session=self.erase_session
        if session is None or self.host._worker is not None or self._confirming:return False
        normal=isinstance(session,NormalSession);fingerprint=(normal_binding if normal else erase_binding)(session);plan=self.plan
        self._confirming=True
        try:
            text=('PERMANENT DATA LOSS: all data on the selected phone will be erased, possibly without any backup. Activation Lock may remain.\n\n'
              'Device: '+friendly_model(session.plan.target.product_type)+'\nFirmware: iOS '+session.plan.firmware.product_version+' • build '+session.plan.firmware.build_version+'\nFile: '+__import__('pathlib').Path(session.plan.firmware.path).name+'\nAction: '+session.intent+'\n'
              +('This also permits entering Recovery for this exact device, or continuing if the same verified device is already in Recovery.\n' if normal else 'Already observed Recovery/DFU target; exact identity will be rechecked.\n')
              +'Apple must authorize this stock firmware. Successful boot/repair is NOT guaranteed. Keep power/USB connected; do not force close during installation.\n\nChoose Erase and proceed only if you accept this loss. Cancel changes nothing.')
            if not self.ask_erase(text):return False
            if self.erase_session is not session or self.plan is not plan or self.plan is not session.plan:
                self.host._show_error('Preparation changed while confirmation was open. Check device and firmware again.');return False
            try:consent=(normal_gui_consent if normal else gui_consent_for)(session,fingerprint,accepted=True)
            except ValueError as exc:self.host._show_error(str(exc));return False
            return self.host._start('erase execution',lambda cancel,progress:(execute_normal if normal else execute_erase)(session,consent,cancel,lambda text:progress(text,None)))
        finally:self._confirming=False
    def receive_execution(self,result):
        self.erase_session=None;self.summary.setText(result['status']+'\nBackend completion is not proof of normal boot, usability or activation. Follow on-device setup; account lock may remain.');self.output.appendPlainText(json.dumps(result,indent=2));self.host.status.setText(result['status']+' — phone boot/usability not verified')
    def set_current_observation(self,observation):self.current_ios.setText(observation.version);self.current_observation=observation
