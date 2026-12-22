[Setup]
AppId={{7C1B0E52-9D4A-4F0B-A6B3-2E5C8D9F1A47}
AppName=Student Assistance System
AppVersion=1.1.0
DefaultDirName={autopf}\StudentAssistance
DefaultGroupName=Student Assistance System
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
AppMutex=StudentAssistanceMutex
OutputDir=installer_output
OutputBaseFilename=StudentAssistance_Setup
UninstallDisplayIcon={app}\StudentAssistance.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
; .env is deliberately NOT included. User data lives in %LOCALAPPDATA%\StudentAssistance
Source: "dist\StudentAssistance\*"; DestDir: "{app}"; Excludes: ".env"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Student Assistance System"; Filename: "{app}\StudentAssistance.exe"
Name: "{group}\Database Settings"; Filename: "{app}\StudentAssistance.exe"; Parameters: "--setup"
Name: "{autodesktop}\Student Assistance System"; Filename: "{app}\StudentAssistance.exe"

[Run]
Filename: "{app}\StudentAssistance.exe"; Description: "Launch Student Assistance System"; Flags: nowait postinstall skipifsilent
