; Album Builder - Windows installer (Spec 24 §4.7, MUSI-0406).
;
; Built by packaging/build-windows.ps1 stage 8 with Inno Setup's ISCC, from the
; one-folder bundle stage 6 made. Not meant to be compiled by hand; the build
; passes these defines:
;   AppVersion  X.Y.Z, read from version.py (INV-24-3)
;   BundleDir   dist\AlbumBuilder (the PyInstaller output)
;   RepoRoot    the checkout
;   OutputDir   dist
;
; Per-user install: no admin prompt, into %LOCALAPPDATA%\Programs. Uninstall
; removes only what this script installed; albums and settings live elsewhere
; (Music\Album Builder, %LOCALAPPDATA%\album-builder) and stay.
;
; Quiet update mode, used by the app's self-update (Spec 28 §4.6 Windows):
;   setup.exe /SILENT /SUPPRESSMSGBOXES /NORESTART /UPDATE /WAITPID=<pid>
; asks nothing, waits for process <pid> (the running app) to exit, installs
; over the existing copy with a progress window, then starts the new version.

#ifndef AppVersion
  #error Define AppVersion, BundleDir, RepoRoot and OutputDir (see the header).
#endif

[Setup]
; Fixed for good: a new AppId would install a second copy beside the first.
AppId={{BB0D823A-7868-439E-A024-4ED224D74686}
AppName=Album Builder
AppVersion={#AppVersion}
AppVerName=Album Builder {#AppVersion}
AppPublisher=milnet01
AppPublisherURL=https://github.com/milnet01/album-builder
AppSupportURL=https://github.com/milnet01/album-builder/issues
AppUpdatesURL=https://github.com/milnet01/album-builder/releases
DefaultDirName={autopf}\Album Builder
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
SetupArchitecture=x64
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#OutputDir}
OutputBaseFilename=AlbumBuilder-{#AppVersion}-windows-x64-setup
SetupIconFile={#RepoRoot}\packaging\album-builder.ico
UninstallDisplayIcon={app}\AlbumBuilder.exe
UninstallDisplayName=Album Builder
Compression=lzma2
SolidCompression=yes
; An update runs unattended; stopping it part-way has no use.
AllowCancelDuringInstall=no
WizardStyle=modern
; An interactive install over a running copy offers to close it.
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ar"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "he"; MessagesFile: "compiler:Languages\Hebrew.isl"
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; SetOldAside moves the bundle's libraries away, so files an older version
; shipped and this one dropped do not linger. It runs here because Setup has
; closed a running copy by now, which it has not at ssInstall.
Type: filesandordirs; Name: "{app}\_internal.del"; BeforeInstall: SetOldAside

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#RepoRoot}\packaging\windows\install-kind.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Album Builder"; Filename: "{app}\AlbumBuilder.exe"
Name: "{autodesktop}\Album Builder"; Filename: "{app}\AlbumBuilder.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\AlbumBuilder.exe"; Description: "{cm:LaunchProgram,Album Builder}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\AlbumBuilder.exe"; Flags: nowait; Check: IsUpdate

[UninstallDelete]
; Anything the app wrote inside its own install folder at run time (such as
; a font cache). User data never lives here (Spec 24 INV-24-4).
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\_internal.old"
Type: filesandordirs; Name: "{app}\_internal.del"
Type: files; Name: "{app}\AlbumBuilder.exe.old"
Type: filesandordirs; Name: "{app}\fontconfig-cache"

[Code]
const
  SYNCHRONIZE = $00100000;
  WAIT_FOR_APP_MS = 120000;

function OpenProcess(DesiredAccess: DWORD; InheritHandle: BOOL; ProcessId: DWORD): THandle;
  external 'OpenProcess@kernel32.dll stdcall';
function WaitForSingleObject(Handle: THandle; Milliseconds: DWORD): DWORD;
  external 'WaitForSingleObject@kernel32.dll stdcall';
function CloseHandle(Handle: THandle): BOOL;
  external 'CloseHandle@kernel32.dll stdcall';

function HasSwitch(const Name: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), Name) = 0 then
    begin
      Result := True;
      Exit;
    end;
end;

{ The app's self-update runs Setup with /UPDATE; only then does Setup start
  the new version itself, since nobody is there to tick "Launch". }
function IsUpdate: Boolean;
begin
  Result := HasSwitch('/UPDATE');
end;

{ The old version stays as _internal.old and AlbumBuilder.exe.old until the
  new one is wholly in place, and comes back if the install fails (INV-24-16).
  An _internal.old found here is from an install that was cut off, by a power
  cut say: it is the last whole version, so it is kept and the part-copied
  _internal goes. }
procedure SetOldAside;
var
  Current, Old, Exe: String;
begin
  Current := ExpandConstant('{app}\_internal');
  Old := Current + '.old';
  Exe := ExpandConstant('{app}\AlbumBuilder.exe');
  if DirExists(Current) and not DirExists(Old) then
    if CopyFile(Exe, Exe + '.old', False) then
      RenameFile(Current, Old);
  { Also when it could not be set aside: the new files need an empty folder. }
  DelTree(Current, True, True, True);
end;

{ Renamed before it is deleted, so a half-deleted copy is never taken for a
  whole one by SetOldAside or PutOldBack. }
procedure DropOld;
var
  Current: String;
begin
  Current := ExpandConstant('{app}\_internal');
  if DirExists(Current + '.old') then
    if not RenameFile(Current + '.old', Current + '.del') then
      Log('Could not rename the old version for deletion.');
  DelTree(Current + '.del', True, True, True);
  DeleteFile(ExpandConstant('{app}\AlbumBuilder.exe.old'));
end;

procedure PutOldBack;
var
  Current, Exe: String;
begin
  Current := ExpandConstant('{app}\_internal');
  Exe := ExpandConstant('{app}\AlbumBuilder.exe');
  Log('The install did not finish: putting the old version back.');
  DelTree(Current, True, True, True);
  if RenameFile(Current + '.old', Current) and FileExists(Exe + '.old') then
  begin
    DeleteFile(Exe);
    RenameFile(Exe + '.old', Exe);
  end;
end;

var
  InstallStarted, InstallFinished: Boolean;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
    InstallStarted := True;
  if CurStep = ssPostInstall then
  begin
    InstallFinished := True;
    DropOld;
  end;
end;

{ Runs after Setup has rolled a failed install back. }
procedure DeinitializeSetup;
begin
  if InstallStarted and not InstallFinished then
    if DirExists(ExpandConstant('{app}\_internal.old')) then
      PutOldBack;
end;

{ /WAITPID=<pid>: wait up to WAIT_FOR_APP_MS for the running app to exit
  before touching its files (Spec 24 section 4.7). }
function InitializeSetup: Boolean;
var
  Pid: Integer;
  Process: THandle;
begin
  Result := True;
  Pid := StrToIntDef(ExpandConstant('{param:WAITPID|0}'), 0);
  if Pid > 0 then
  begin
    Process := OpenProcess(SYNCHRONIZE, False, Pid);
    if Process <> 0 then
    begin
      WaitForSingleObject(Process, WAIT_FOR_APP_MS);
      CloseHandle(Process);
    end;
  end;
end;
