Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!define PRODUCT "NexoVision Desktop 1.0.1"
!define DEST "$LOCALAPPDATA\Programs\NexoVision-1.0.1"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\NexoVision-1.0.1"
Name "${PRODUCT}"
OutFile "NexoVision-1.0.1-Setup-x64.exe"
RequestExecutionLevel user
InstallDir "${DEST}"
SetCompressor /SOLID zlib
VIProductVersion "1.0.1.0"
VIAddVersionKey "ProductName" "NexoVision Desktop"
VIAddVersionKey "FileDescription" "Instalador de NexoVision Desktop"
VIAddVersionKey "FileVersion" "1.0.1"
VIAddVersionKey "LegalCopyright" "Copyright (c) 2026 Fabio Romero"
!define MUI_ICON "NexoVision.ico"
!define MUI_UNICON "NexoVision.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "NexoVision Desktop"
!define MUI_WELCOMEPAGE_TEXT "$(WelcomeText)"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\NexoVision.exe"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Spanish"
LangString WelcomeText ${LANG_SPANISH} "Instalación para tu usuario de Windows x64. El primer inicio prepara los componentes desde Internet (169 MiB) o una carpeta downloads local. Cerrá NexoVision antes de continuar."
LangString WelcomeText ${LANG_ENGLISH} "Per-user installation for Windows x64. First launch prepares components from the Internet (169 MiB) or a local downloads folder. Close NexoVision before proceeding."
LangString Shortcut ${LANG_SPANISH} "Acceso directo en el escritorio"
LangString Shortcut ${LANG_ENGLISH} "Desktop shortcut"
LangString Modules ${LANG_SPANISH} "Visor y acceso en Inicio"
LangString Modules ${LANG_ENGLISH} "Viewer and Start menu shortcut"

Function .onInit
  ${IfNot} ${Silent}
    !insertmacro MUI_LANGDLL_DISPLAY
  ${EndIf}
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Windows x64 required. Se requiere Windows de 64 bits."
    Abort
  ${EndIf}
  StrCpy $INSTDIR "${DEST}"
FunctionEnd

Section "$(Modules)" SEC_APP
  SectionIn RO
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  SetOverwrite on
  File /r "payload\*"
  WriteUninstaller "$INSTDIR\Desinstalar.exe"
  CreateShortcut "$SMPROGRAMS\${PRODUCT}.lnk" "$INSTDIR\NexoVision.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "${PRODUCT}"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.0.1"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\NexoVision.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section /o "$(Shortcut)" SEC_DESKTOP
  CreateShortcut "$DESKTOP\${PRODUCT}.lnk" "$INSTDIR\NexoVision.exe"
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_APP} "$(Modules)"
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_DESKTOP} "$(Shortcut)"
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  SetShellVarContext current
  StrCpy $INSTDIR "${DEST}"
  Delete "$SMPROGRAMS\${PRODUCT}.lnk"
  Delete "$DESKTOP\${PRODUCT}.lnk"
  !include "remove-files.nsh"
  Delete "$INSTDIR\Desinstalar.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
