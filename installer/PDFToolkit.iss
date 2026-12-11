; Inno Setup script for the PDF Processing Toolkit desktop app.
;
; Build the app first (dist\PDFToolkit\ must exist):
;   python -m PyInstaller --noconfirm PDFToolkit.spec
; Then compile this file with ISCC.exe or the Inno Setup IDE.

#define MyAppName "PDF Processing Toolkit"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "PDF Toolkit"
#define MyAppExeName "PDFToolkit.exe"

[Setup]
AppId={{8E0F0D3A-6B8C-4F2E-9A1D-3C5B7E9F2A64}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\PDF Toolkit
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename=PDFToolkit-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Per-user install: no admin prompt, installs under %LOCALAPPDATA%\Programs.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\PDFToolkit\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
