"""Original activation/carrier/checker UI, fixed terminal examples; no arbitrary shell."""
import json,platform
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QPushButton,QPlainTextEdit,QLineEdit,QFormLayout,QInputDialog
from .activation import diagnostics,diagnostics_snapshot,carrier_guidance,prepare_activation,activation_phrase,activation_consent,execute_activation
from .jailbreak import check_compatibility

class ServicesView(QWidget):
    def __init__(self,host):
        super().__init__(host);self.host=host;self.session=None;self.revision=0
        layout=QVBoxLayout(self)
        label=QLabel('Activation • Carrier • Compatibility checker\nStatus query is read-only. Retry sends device activation data to Apple only after separate consent. No account unlock, exploit execution or arbitrary terminal.');label.setWordWrap(True);layout.addWidget(label)
        self.devices=QComboBox();self.devices.addItem('Select an observed normal-mode device',None);self.devices.currentIndexChanged.connect(self.invalidate);layout.addWidget(self.devices)
        self.status_button=QPushButton('Read actual exposed ActivationState / diagnostics');self.status_button.clicked.connect(self.query);layout.addWidget(self.status_button)
        self.prepare_button=QPushButton('Prepare supported Apple activation retry — no activation yet');self.prepare_button.clicked.connect(self.prepare);layout.addWidget(self.prepare_button)
        self.run_button=QPushButton('Confirm Apple data transfer and retry activation…');self.run_button.setEnabled(False);self.run_button.clicked.connect(self.run);layout.addWidget(self.run_button)
        form=QFormLayout();self.product=QLineEdit();self.chip=QLineEdit();self.ios=QLineEdit();self.build=QLineEdit()
        for name,field in [('Checker ProductType (observed or user-reported)',self.product),('Exact chip ID (explicit 0x hex)',self.chip),('Exact stable iOS version',self.ios),('Exact build (unknown/beta stays unknown)',self.build)]:form.addRow(name,field)
        self.checker_form=form;self.host_os=QComboBox();self.host_os.addItems(['Windows','Linux','Darwin','on-device','WSL','unknown']);self.host_os.setCurrentText(platform.system());form.addRow('Checker host platform',self.host_os)
        self.mode=QComboBox();self.mode.addItems(['unknown','normal','recovery','dfu']);form.addRow('Mode (user-described unless observed)',self.mode);layout.addLayout(form)
        self.check_button=QPushButton('Check documented jailbreak compatibility ONLY — no downloads/run');self.check_button.clicked.connect(self.check);layout.addWidget(self.check_button)
        self.output=QPlainTextEdit();self.output.setReadOnly(True);self.output.document().setMaximumBlockCount(500);layout.addWidget(self.output,1)
        self.output.setPlainText(json.dumps(carrier_guidance(),indent=2)+'\n\nFIXED TERMINAL EXAMPLES (our CLI; no arbitrary command runner):\npython -m openfonerecover activation-status --udid OBSERVED_UDID\npython -m openfonerecover activation-prepare --udid OBSERVED_UDID\npython -m openfonerecover carrier-guidance\npython -m openfonerecover jailbreak-check --help\npython -m openfonerecover downgrade-prepare FILE.ipsw --ecid OBSERVED_ECID\nRun commands require separate interactive consent; no action is performed by these displayed examples.')
    def invalidate(self,*args):self.revision+=1;self.session=None;self.run_button.setEnabled(False)
    def set_devices(self,rows):
        self.devices.blockSignals(True);self.devices.clear();self.devices.addItem('Select an observed normal-mode device',None)
        for row in rows:
            if row.get('backend')=='libimobiledevice' and row.get('identifier_kind')=='UDID':self.devices.addItem(row.get('product_type') or 'Model unknown',row.get('identifier'))
        self.devices.blockSignals(False);self.invalidate()
    def selected(self):
        value=self.devices.currentData()
        if not value:self.host._show_error('Select an observed normal-mode device first; no action performed.')
        return value
    def query(self):
        udid=self.selected()
        if not udid:return False
        revision=self.revision
        return self.host._start('activation status',lambda cancel,progress:(revision,diagnostics_snapshot(udid)))
    def prepare(self):
        udid=self.selected()
        if not udid:return False
        self.invalidate();revision=self.revision
        return self.host._start('activation preparation',lambda cancel,progress:(revision,prepare_activation(udid)))
    def receive(self,kind,result):
        if kind=='activation retry':
            self.session=None;self.output.setPlainText(json.dumps(result,indent=2));self.host.status.setText(result['status']+' — no Activation Lock/carrier inference');return
        revision,value=result
        if revision!=self.revision:return
        if kind=='activation preparation':
            self.session=value;self.output.setPlainText('PREPARED, not activated. Separate Apple data-transfer consent required.\n'+json.dumps(value.target.public(),indent=2)+'\n'+value.backend.version)
        else:
            value,snapshot=value
            if snapshot is not None:self.host.firmware_view.set_current_observation(snapshot)
            self.output.setPlainText(json.dumps(value,indent=2)+'\n\n'+json.dumps(carrier_guidance(value.get('observation',{}).get('sim_status')),indent=2))
            observation=value.get('observation',{});self.product.setText(observation.get('product',''));self.ios.setText(observation.get('version',''));self.build.setText(observation.get('build',''))
        self.host.status.setText('Activation '+kind+' completed; not an account-lock diagnosis')
    def run(self):
        session=self.session
        if session is None or self.host._worker is not None:return False
        text,ok=QInputDialog.getMultiLineText(self,'Consent — normal Apple activation','Device activation identifiers/information will be sent to Apple using verified TLS. No account unlock guarantee. No Apple passwords collected; challenges go to official on-device flow.\nType EXACT acknowledgement:\n'+activation_phrase(session),'')
        if not ok:return False
        if self.session is not session:return False
        try:consent=activation_consent(session,text)
        except ValueError as exc:self.host._show_error(str(exc));return False
        return self.host._start('activation retry',lambda cancel,progress:execute_activation(session,consent,on_event=lambda text:progress(text,None)))
    def check(self):
        try:chip=int(self.chip.text(),16) if self.chip.text().startswith('0x') else None
        except ValueError:chip=None
        result=check_compatibility(self.product.text().strip(),chip,self.ios.text().strip(),self.build.text().strip(),self.host_os.currentText(),self.mode.currentText())
        self.output.setPlainText(json.dumps(result,indent=2))
    def busy(self,value):
        self.devices.setEnabled(not value)
        for button in (self.status_button,self.prepare_button,self.check_button):button.setEnabled(not value)
        self.run_button.setEnabled(not value and self.session is not None and not self.session.consumed)

    def show_mode(self,kind):
        compatibility=kind=='compatibility'
        for widget in (self.devices,self.status_button,self.prepare_button,self.run_button):widget.setVisible(not compatibility)
        for widget in (self.product,self.chip,self.ios,self.build,self.host_os,self.mode):
            widget.setVisible(compatibility)
            label=self.checker_form.labelForField(widget)
            if label:label.setVisible(compatibility)
        self.check_button.setVisible(compatibility)
