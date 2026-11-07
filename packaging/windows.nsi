; Cross-platform NSIS 3.x build. Payload files are Windows AMD64, not host binaries.
Unicode True
!include "MUI2.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
Name "OpenFoneRecover 0.2.0 (read-only utilities)"
OutFile "${OUTPUT}"
RequestExecutionLevel user
SetCompressor /SOLID lzma
InstallDir "$LOCALAPPDATA\Programs\OpenFoneRecover-0.2.0"
CRCCheck force
VIProductVersion "0.2.0.0"
VIAddVersionKey "ProductName" "OpenFoneRecover"
VIAddVersionKey "FileDescription" "Unsigned per-user OpenFoneRecover installer"
VIAddVersionKey "LegalCopyright" "OpenFoneRecover contributors; third-party notices included"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  SetShellVarContext current
  ; Fixed, versioned per-user location; do not let /D redirect deletion or overwrite.
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\OpenFoneRecover-0.2.0"
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "Windows x64 is required."
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_OK|MB_ICONSTOP "Windows 10 1809 or newer / Windows 11 x64 is required."
    Abort
  ${EndIf}
  ReadRegStr $0 HKLM "SOFTWARE\Microsoft\Windows NT\CurrentVersion" "CurrentBuildNumber"
  IntCmp $0 17763 build_ok too_old build_ok
  too_old:
    MessageBox MB_OK|MB_ICONSTOP "Windows 10 build 17763 (1809) or newer is required."
    Abort
  build_ok:
  IfFileExists "$INSTDIR\*.*" 0 fresh
    MessageBox MB_OK|MB_ICONSTOP "This version's install directory already contains files. Uninstall the old copy first; no files were overwritten."
    Abort
  fresh:
FunctionEnd

Section "OpenFoneRecover"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "${PAYLOAD}/*"
  FileOpen $0 "$INSTDIR\ofr-install-marker.txt" w
  FileWrite $0 "OpenFoneRecover-0.2.0"
  FileClose $0
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\OpenFoneRecover 0.2"
  CreateShortcut "$SMPROGRAMS\OpenFoneRecover 0.2\OpenFoneRecover.lnk" "$INSTDIR\pythonw.exe" '-B -m openfonerecover.desktop'
  CreateShortcut "$SMPROGRAMS\OpenFoneRecover 0.2\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\OpenFoneRecover 0.2.lnk" "$INSTDIR\pythonw.exe" '-B -m openfonerecover.desktop'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenFoneRecover0.2" "DisplayName" "OpenFoneRecover 0.2.0"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenFoneRecover0.2" "DisplayVersion" "0.2.0"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenFoneRecover0.2" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenFoneRecover0.2" "InstallLocation" "$INSTDIR"
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenFoneRecover0.2" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenFoneRecover0.2" "NoRepair" 1
SectionEnd

Function un.onInit
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\OpenFoneRecover-0.2.0"
  IfFileExists "$INSTDIR\ofr-install-marker.txt" 0 invalid
  FileOpen $0 "$INSTDIR\ofr-install-marker.txt" r
  FileRead $0 $1
  FileClose $0
  StrCmp $1 "OpenFoneRecover-0.2.0" valid invalid
  invalid:
    MessageBox MB_OK|MB_ICONSTOP "Installation marker missing or invalid; refusing removal."
    Abort
  valid:
FunctionEnd

Section "Uninstall"
  SetShellVarContext current
  !include "${UNINSTALL_LIST}"
  Delete "$INSTDIR\ofr-install-marker.txt"
  Delete "$INSTDIR\Uninstall.exe"
  ; No RMDir /r: unknown files/backups/exports are deliberately preserved.
  RMDir "$INSTDIR"
  Delete "$DESKTOP\OpenFoneRecover 0.2.lnk"
  Delete "$SMPROGRAMS\OpenFoneRecover 0.2\OpenFoneRecover.lnk"
  Delete "$SMPROGRAMS\OpenFoneRecover 0.2\Uninstall.lnk"
  RMDir "$SMPROGRAMS\OpenFoneRecover 0.2"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\OpenFoneRecover0.2"
SectionEnd
