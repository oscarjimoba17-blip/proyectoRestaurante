#define AppName "POS Restaurante"
#define AppVersion "1.1.7"
#define AppPublisher "Restaurante"
#define AppExeName "POSRestaurante.exe"
#define ProjectRoot AddBackslash(SourcePath) + ".."
#define BuildRoot GetEnv("POS_RESTAURANTE_BUILD")
#define DistDir BuildRoot + "\dist\POSRestaurante"

[Setup]
AppId={{C3CC18E8-54AA-41E6-B3C2-94DD486EA0C9}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\POSRestaurante
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
OutputDir={#BuildRoot}\installer-output
OutputBaseFilename=POSRestaurante-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
Uninstallable=yes

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\POS Restaurante"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\POS Restaurante"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Iniciar POS Restaurante"; Flags: nowait postinstall skipifsilent
