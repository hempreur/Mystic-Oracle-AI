; Installateur Windows. Compilation : ISCC installation\installateur.iss
#define Nom "Mystic Oracle AI"
#ifndef Version
  #define Version "1.2.0"
#endif

[Setup]
AppId={{7C1B5E0A-6B0E-4C57-9E0B-61A2D5F0C361}
AppName={#Nom}
AppVersion={#Version}
AppPublisher=hempreur
AppPublisherURL=https://github.com/hempreur/Mystic-Oracle-AI
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Mystic Oracle AI
DisableProgramGroupPage=yes
; Installation pour l'utilisateur courant : aucun droit d'administrateur n'est demandé.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=MysticOracleAI-{#Version}-Installation
SetupIconFile=..\mystic_oracle\ressources\images\icone.ico
UninstallDisplayIcon={app}\MysticOracleAI.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "bureau"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\MysticOracleAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\docs\GUIDE-UTILISATEUR.md"; DestDir: "{app}"; DestName: "Guide utilisateur.txt"; Flags: ignoreversion
Source: "..\docs\LICENCES-TIERCES.md"; DestDir: "{app}"; DestName: "Licences tierces.txt"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#Nom}"; Filename: "{app}\MysticOracleAI.exe"
Name: "{autodesktop}\{#Nom}"; Filename: "{app}\MysticOracleAI.exe"; Tasks: bureau

[Run]
Filename: "{app}\MysticOracleAI.exe"; Description: "{cm:LaunchProgram,{#Nom}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Retire le rappel quotidien de la carte du jour, s'il a été programmé (voir mystic_oracle/systeme/rappel.py).
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /F /TN ""Mystic Oracle AI - carte du jour ({username})"""; Flags: runhidden; RunOnceId: "RappelQuotidien"

[Code]
procedure CurUninstallStepChanged(Etape: TUninstallStep);
var
  Donnees: String;
begin
  Donnees := ExpandConstant('{localappdata}\MysticOracleAI');
  if (Etape = usPostUninstall) and DirExists(Donnees) and not UninstallSilent then
    if MsgBox('Supprimer aussi vos consultations, votre journal et vos réglages ?' + #13#10 +
              'Choisissez Non pour les conserver.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Donnees, True, True, True);
end;
