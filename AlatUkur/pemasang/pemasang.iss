; Naskah installer Belajar Alat Ukur. Dijalankan oleh buat_installer.py, yang mengisi:
;   Versi   nomor versinya            Sumber  folder hasil PyInstaller
;   Gambar  folder gambar dan ikon    Hasil   folder tempat installernya ditulis

#define Nama "Belajar Alat Ukur"
#define Program "BelajarAlatUkur.exe"
#define Data "{localappdata}\BelajarAlatUkur"

[Setup]
; Jangan diubah: dengan nomor ini versi baru dikenali sebagai pembaruan versi lama.
AppId={{6B0E7C52-3A0F-4B8D-9A57-2C1F4E8D7A31}
AppName={#Nama}
AppVersion={#Versi}
AppVerName={#Nama} {#Versi}
VersionInfoVersion={#Versi}
VersionInfoDescription=Pemasangan {#Nama}
; Untuk pengguna ini saja, jadi tidak perlu hak administrator.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#Nama}
DisableProgramGroupPage=yes
DisableWelcomePage=no
DisableDirPage=auto
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
AppMutex=BelajarAlatUkurBerjalan
OutputDir={#Hasil}
OutputBaseFilename=Pasang-BelajarAlatUkur-{#Versi}
SetupIconFile={#Gambar}\ikon.ico
UninstallDisplayIcon={app}\{#Program}
UninstallDisplayName={#Nama}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern dynamic
WizardImageFile={#Gambar}\besar-1.bmp,{#Gambar}\besar-2.bmp
WizardSmallImageFile={#Gambar}\kecil-1.bmp,{#Gambar}\kecil-2.bmp
WizardImageFileDynamicDark={#Gambar}\besar-1.bmp,{#Gambar}\besar-2.bmp
WizardSmallImageFileDynamicDark={#Gambar}\kecil-1.bmp,{#Gambar}\kecil-2.bmp

[Languages]
Name: "id"; MessagesFile: "compiler:Default.isl,Indonesia.isl"

[Tasks]
Name: "desktop"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "kemajuan"; Description: "{cm:KemajuanSalin}"; GroupDescription: "{cm:KemajuanJudul}"; Check: AdaKemajuan

[InstallDelete]
; Pustaka versi lama dibuang dulu supaya tidak bercampur dengan yang baru.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Sumber}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "terpasang.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
; Kemajuan dari exe tunggal yang sefolder dengan installer ini. Yang sudah ada tidak ditimpa.
#define Salin "external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall"
#define Isi(str Folder, str Berkas) \
  'Source: "{src}\' + Folder + '\' + Berkas + '"; DestDir: "' + Data + '\' + Folder + \
  '"; Flags: ' + Salin + '; Tasks: kemajuan'
#define IsiFolder(str Folder, str Nama) \
  'Source: "{src}\' + Folder + '\' + Nama + '\*"; DestDir: "' + Data + '\' + Folder + '\' + Nama + \
  '"; Flags: ' + Salin + ' recursesubdirs createallsubdirs; Tasks: kemajuan'
#emit Isi("Multimeter", "kemajuan.json")
#emit Isi("MultimeterDigital", "digital.json")
#emit Isi("LcrMeter", "lcr.json")
#emit Isi("Osiloskop", "osiloskop.json")
#emit Isi("LogicAnalyzer", "logika.json")
#emit Isi("Pembangkit", "pembangkit.json")
#emit Isi("CatuDaya", "catudaya.json")
#emit Isi("Lab", "lab.json")
#emit IsiFolder("Osiloskop", "kartu_sd")
#emit IsiFolder("Osiloskop", "catatan_foto")
#emit IsiFolder("Pembangkit", "kartu_sd")
#emit IsiFolder("Pembangkit", "catatan_foto")
#emit IsiFolder("CatuDaya", "usb")
#emit IsiFolder("CatuDaya", "catatan_foto")
#emit IsiFolder("Lab", "kartu_sd")
#emit IsiFolder("Lab", "usb")
Source: "{src}\tampilan.json"; DestDir: "{#Data}"; Flags: {#Salin}; Tasks: kemajuan

[Icons]
Name: "{autoprograms}\{#Nama}"; Filename: "{app}\{#Program}"
Name: "{autodesktop}\{#Nama}"; Filename: "{app}\{#Program}"; Tasks: desktop

[Run]
Filename: "{app}\{#Program}"; Description: "{cm:LaunchProgram,{#Nama}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  JumlahAlat = 8;

function NamaKemajuan(I: Integer): String;
begin
  case I of
    0: Result := 'Multimeter\kemajuan.json';
    1: Result := 'MultimeterDigital\digital.json';
    2: Result := 'LcrMeter\lcr.json';
    3: Result := 'Osiloskop\osiloskop.json';
    4: Result := 'LogicAnalyzer\logika.json';
    5: Result := 'Pembangkit\pembangkit.json';
    6: Result := 'CatuDaya\catudaya.json';
  else
    Result := 'Lab\lab.json';
  end;
end;

{ Ditawarkan hanya jika ada yang bisa disalin dan belum ada kemajuan di komputer ini. }
function AdaKemajuan(): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 0 to JumlahAlat - 1 do
  begin
    if FileExists(ExpandConstant('{#Data}\') + NamaKemajuan(I)) then
    begin
      Result := False;
      Exit;
    end;
    if FileExists(ExpandConstant('{src}\') + NamaKemajuan(I)) then
      Result := True;
  end;
end;

{ Kemajuan belajar tetap disimpan, kecuali pengguna sendiri meminta menghapusnya. }
procedure CurUninstallStepChanged(Langkah: TUninstallStep);
var
  Folder: String;
begin
  Folder := ExpandConstant('{#Data}');
  if (Langkah = usPostUninstall) and DirExists(Folder) and not UninstallSilent then
    if MsgBox(CustomMessage('KemajuanHapus'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Folder, True, True, True);
end;
