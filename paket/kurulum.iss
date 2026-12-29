; Windows kurulum sihirbazı (Inno Setup).  Yönetici şifresi istemez.
#define Surum GetEnv("SURUM")
[Setup]
AppId={{7C0C1B0E-6B7D-4C0B-9C55-6F1D5B0E24A1}
AppName=VelanyaCraft
AppVersion={#Surum}
AppPublisher=eymenegetekiner-alt
AppPublisherURL=https://github.com/eymenegetekiner-alt/Velanya-PC
DefaultDirName={localappdata}\Programs\VelanyaCraft
DisableProgramGroupPage=yes
DisableDirPage=no
AppendDefaultDirName=yes
DirExistsWarning=no
PrivilegesRequired=lowest
OutputDir=..
OutputBaseFilename=VelanyaCraft-Setup
SetupIconFile=simge.ico
UninstallDisplayIcon={app}\VelanyaCraft.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"
[Tasks]
Name: "masaustu"; Description: "{cm:CreateDesktopIcon}"
[Files]
Source: "..\VelanyaCraft.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\VelanyaCraft"; Filename: "{app}\VelanyaCraft.exe"
Name: "{autodesktop}\VelanyaCraft"; Filename: "{app}\VelanyaCraft.exe"; Tasks: masaustu
[Run]
Filename: "{app}\VelanyaCraft.exe"; Description: "{cm:LaunchProgram,VelanyaCraft}"; Flags: nowait postinstall skipifsilent
[UninstallDelete]
Type: files; Name: "{app}\VelanyaCraft.exe.eski"
