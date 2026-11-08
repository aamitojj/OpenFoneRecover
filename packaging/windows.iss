#define AppVersion "0.8.0"
[Setup]
AppId={{CB7E67D8-2302-4A45-A0B5-B056637E3935}
AppName=OpenFoneRecover
AppVersion={#AppVersion}
AppPublisher=OpenFoneRecover contributors
DefaultDirName={localappdata}\Programs\OpenFoneRecover
DefaultGroupName=OpenFoneRecover
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\artifacts
OutputBaseFilename=OpenFoneRecover-0.8.0-win-x64-setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
LicenseFile=..\LICENSE
UninstallDisplayIcon={app}\OpenFoneRecover.exe
DisableProgramGroupPage=yes
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\dist\OpenFoneRecover\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\OpenFoneRecover"; Filename: "{app}\OpenFoneRecover.exe"
Name: "{autodesktop}\OpenFoneRecover"; Filename: "{app}\OpenFoneRecover.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\OpenFoneRecover.exe"; Description: "Launch OpenFoneRecover"; Flags: nowait postinstall skipifsilent unchecked
