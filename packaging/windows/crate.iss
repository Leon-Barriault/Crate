; The installer of Crate for Windows. One script for both kinds.
; packaging/windows/build.py fills in Version, Kind and Folder.

#if !Defined(Version) || !Defined(Kind) || !Defined(Folder)
  #error Run packaging/windows/build.py. It gives this script what it needs.
#endif

[Setup]
AppId={{5B0C7F5E-2C0B-4B7B-9C53-6D1B7E0B9A41}
AppName=Crate
AppVersion={#Version}
AppVerName=Crate {#Version}
AppPublisher=Léon Barriault
AppPublisherURL=https://github.com/Leon-Barriault/Crate
AppSupportURL=https://github.com/Leon-Barriault/Crate/issues
VersionInfoVersion={#Version}
; For one person, in that person's own folder. No administrator is needed, and
; nothing of Windows itself can be changed.
PrivilegesRequired=lowest
DefaultDirName={userpf}\Crate
MinVersion=10.0
#if Kind == "64-bit"
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#endif
; One page and one button. There is nothing to choose.
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyMemo=yes
ShowLanguageDialog=no
WizardStyle=modern dynamic
WizardSmallImageFile=..\..\crate\static\icon-256.png
SetupIconFile=..\..\crate\static\crate.ico
UninstallDisplayName=Crate
UninstallDisplayIcon={app}\crate\static\crate.ico
OutputBaseFilename=Crate-Setup-{#Version}-{#Kind}
Compression=lzma2/max
SolidCompression=yes

[Languages]
Name: en; MessagesFile: compiler:Default.isl
Name: fr; MessagesFile: compiler:Languages\French.isl

[CustomMessages]
en.What=Copy albums from Plex to an MP3 player
fr.What=Copier des albums de Plex vers un baladeur MP3
en.Copying=Crate is copying songs to your player.%n%nWait until it is done, and try again.
fr.Copying=Crate copie des chansons sur votre baladeur.%n%nAttendez la fin de la copie, puis réessayez.
en.StillCopying=Crate is still copying songs. Start this again when it is done.
fr.StillCopying=Crate copie encore des chansons. Recommencez quand la copie est terminée.
en.Forget=Should this computer also forget your Plex sign-in and your settings?%n%nThe music on your player stays in any case.
fr.Forget=Cet ordinateur doit-il aussi oublier votre connexion à Plex et vos réglages ?%n%nLa musique de votre baladeur reste dans tous les cas.

[InstallDelete]
; An update leaves no file of the older version behind.
Type: filesandordirs; Name: "{app}\crate"
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "{#Folder}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{userprograms}\Crate"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\Crate.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\crate\static\crate.ico"; Comment: "{cm:What}"

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\Crate.pyw"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Crate}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\crate"
Type: filesandordirs; Name: "{app}\python"

[Code]
{ Windows does not replace files that are in use. A Crate that is open ends when it
  is asked to, unless it is copying. }
function CrateIsClosed: Boolean;
var
  Answer: Integer;
  Python: String;
begin
  Python := ExpandConstant('{app}\python\pythonw.exe');
  Result := True;
  if FileExists(Python) then
    if Exec(Python, '"' + ExpandConstant('{app}\Crate.pyw') + '" --quit', '', SW_HIDE,
        ewWaitUntilTerminated, Answer) then
      Result := Answer = 0;
end;

function NothingIsCopied: Boolean;
begin
  Result := CrateIsClosed;
  while not Result do
  begin
    if SuppressibleMsgBox(CustomMessage('Copying'), mbInformation, MB_RETRYCANCEL, IDCANCEL) <> IDRETRY then
      Exit;
    Result := CrateIsClosed;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if not NothingIsCopied then
    Result := CustomMessage('StillCopying');
end;

function InitializeUninstall: Boolean;
begin
  Result := NothingIsCopied;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Remembered: String;
begin
  Remembered := ExpandConstant('{localappdata}\Crate');
  if (CurUninstallStep = usPostUninstall) and DirExists(Remembered) then
    if SuppressibleMsgBox(CustomMessage('Forget'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(Remembered, True, True, True);
end;
