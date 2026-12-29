; Windows kurulum sihirbazı (Inno Setup).  Yönetici izni ister, klasör seçilir.
#define Surum GetEnv("SURUM")
[Setup]
AppId={{7C0C1B0E-6B7D-4C0B-9C55-6F1D5B0E24A1}
AppName=VelanyaCraft
AppVersion={#Surum}
AppPublisher=eymenegetekiner-alt
AppPublisherURL=https://github.com/eymenegetekiner-alt/Velanya-PC
DefaultDirName={autopf}\VelanyaCraft
DisableProgramGroupPage=yes
DisableDirPage=no
AppendDefaultDirName=yes
DirExistsWarning=no
PrivilegesRequired=admin
UsedUserAreasWarning=no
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
[Dirs]
; oyun kendini güncelleyebilsin
Name: "{app}"; Permissions: users-modify
[InstallDelete]
; izinsiz kurulan eski sürüm (1.0.26 ve öncesi)
Type: filesandordirs; Name: "{localappdata}\Programs\VelanyaCraft"
Type: files; Name: "{userdesktop}\VelanyaCraft.lnk"
Type: files; Name: "{userprograms}\VelanyaCraft.lnk"
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{7C0C1B0E-6B7D-4C0B-9C55-6F1D5B0E24A1}_is1"; ValueType: none; Flags: deletekey dontcreatekey
[Files]
Source: "..\VelanyaCraft.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\VelanyaCraft"; Filename: "{app}\VelanyaCraft.exe"
Name: "{autodesktop}\VelanyaCraft"; Filename: "{app}\VelanyaCraft.exe"; Tasks: masaustu
[Run]
Filename: "{app}\VelanyaCraft.exe"; Description: "{cm:LaunchProgram,VelanyaCraft}"; Flags: nowait postinstall skipifsilent
[UninstallDelete]
Type: files; Name: "{app}\VelanyaCraft.exe.eski"
[Code]
{ Kur düğmesinde yönetici kalkanı }
procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpReady then
    SendMessage(WizardForm.NextButton.Handle, $160C, 0, 1)
  else
    SendMessage(WizardForm.NextButton.Handle, $160C, 0, 0);
end;
