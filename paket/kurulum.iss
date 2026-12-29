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
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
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
const
  ANAHTAR = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{7C0C1B0E-6B7D-4C0B-9C55-6F1D5B0E24A1}_is1';
var
  Sayfa: TInputOptionWizardPage;
  EskiSurum, Kaldirici, EskiYer: String;
  GuncelleNo, OnarNo, KaldirNo: Integer;
  Yuklu, Bitti: Boolean;

function Oku(Kok: Integer): Boolean;
begin
  Result := RegQueryStringValue(Kok, ANAHTAR, 'UninstallString', Kaldirici);
  if Result then begin
    RegQueryStringValue(Kok, ANAHTAR, 'DisplayVersion', EskiSurum);
    RegQueryStringValue(Kok, ANAHTAR, 'InstallLocation', EskiYer);
    Kaldirici := RemoveQuotes(Kaldirici);
    Result := FileExists(Kaldirici);
  end;
end;

{ -1: yüklü olan daha eski, 0: aynı, 1: daha yeni }
function Karsilastir: Integer;
var
  a, b: Int64;
  v: String;
begin
  { oyun kendini güncellediyse gerçek sürüm .exe'nin içindedir }
  if GetVersionNumbersString(AddBackslash(EskiYer) + 'VelanyaCraft.exe', v) and (v <> '0.0.0.0') then
    EskiSurum := Copy(v, 1, Length(v) - 2);
  Result := -1;
  if StrToVersion(EskiSurum, a) and StrToVersion('{#Surum}', b) then
    Result := ComparePackedVersion(a, b);
end;

procedure InitializeWizard;
var
  k: Integer;
begin
  GuncelleNo := -1;
  OnarNo := -1;
  Yuklu := Oku(HKLM) or Oku(HKCU);
  if not Yuklu then
    exit;
  k := Karsilastir;
  Sayfa := CreateInputOptionPage(wpWelcome, 'VelanyaCraft zaten yüklü', 'Ne yapmak istersin?',
    'Yüklü sürüm: ' + EskiSurum + '     Bu dosyadaki sürüm: {#Surum}', True, False);
  if k < 0 then
    GuncelleNo := Sayfa.Add('Güncelle: ' + EskiSurum + ' sürümünden {#Surum} sürümüne');
  if k > 0 then
    OnarNo := Sayfa.Add('Eski sürüme dön: {#Surum}')
  else
    OnarNo := Sayfa.Add('Onar: dosyaları yeniden kur');
  KaldirNo := Sayfa.Add('Kaldır: oyunu bilgisayardan sil');
  Sayfa.SelectedValueIndex := 0;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  { yüklüyse yeri ve kısayolu yeniden sorma }
  Result := Yuklu and ((PageID = wpSelectDir) or (PageID = wpSelectTasks));
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  if Bitti then
    Confirm := False;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  kod: Integer;
begin
  Result := True;
  if Yuklu and (CurPageID = Sayfa.ID) and (Sayfa.SelectedValueIndex = KaldirNo) then begin
    Result := False;
    if SuppressibleMsgBox('VelanyaCraft kaldırılsın mı? Kayıtlı oyunun silinmez.', mbConfirmation, MB_YESNO, IDYES) <> IDYES then
      exit;
    WizardForm.Hide;
    if Exec(Kaldirici, '/SILENT /SUPPRESSMSGBOXES', '', SW_SHOW, ewWaitUntilTerminated, kod) and (kod = 0) then
      SuppressibleMsgBox('VelanyaCraft kaldırıldı.', mbInformation, MB_OK, IDOK)
    else
      SuppressibleMsgBox('Kaldırılamadı. Oyun açıksa kapatıp tekrar dene.', mbError, MB_OK, IDOK);
    Bitti := True;
    WizardForm.Close;
  end;
end;

{ Kur düğmesinde yönetici kalkanı }
procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpReady then
    SendMessage(WizardForm.NextButton.Handle, $160C, 0, 1)
  else
    SendMessage(WizardForm.NextButton.Handle, $160C, 0, 0);
end;
