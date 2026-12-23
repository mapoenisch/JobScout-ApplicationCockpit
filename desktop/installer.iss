[Setup]
AppId=JobScout.Cockpit
AppName=JobScout
AppVersion=3.0
DefaultDirName={localappdata}\Programs\JobScout
DefaultGroupName=JobScout
PrivilegesRequired=lowest
OutputDir={#Ausgabeordner}
OutputBaseFilename=JobScout-Setup
UninstallDisplayIcon={app}\JobScout.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Files]
Source: "{#Quellordner}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\JobScout"; Filename: "{app}\JobScout.exe"
Name: "{autodesktop}\JobScout"; Filename: "{app}\JobScout.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknüpfung erstellen"; Flags: unchecked

[Run]
Filename: "{app}\JobScout.exe"; Description: "JobScout starten"; Flags: nowait postinstall skipifsilent
