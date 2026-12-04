; instalador.iss - Instalador de CopyTec POS (Inno Setup 6.3 o más nuevo)
; Se compila DESPUÉS de construir el programa (construir_exe.bat), porque empaqueta dist\CopyTec POS.
; Para publicar una versión nueva: sube el número de Version, vuelve a construir y a compilar.

#define NombreApp "CopyTec POS"
#define Version   "1.0.0"
#define ExeNombre "CopyTec POS.exe"

[Setup]
; Identificador único de la aplicación. NO lo cambies nunca: así una versión nueva se instala
; encima de la anterior (actualiza el programa y conserva los datos).
AppId={{50560107-A973-4B06-810A-A0A07842D482}
AppName={#NombreApp}
AppVersion={#Version}
AppPublisher=CopyTec
DefaultDirName={autopf}\{#NombreApp}
DefaultGroupName={#NombreApp}
DisableProgramGroupPage=yes
OutputDir=instalador
OutputBaseFilename=Instalar_CopyTec_POS_{#Version}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
PrivilegesRequired=admin
CloseApplications=yes
UninstallDisplayIcon={app}\{#ExeNombre}
#if FileExists("assets\copytec.ico")
SetupIconFile=assets\copytec.ico
#endif

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\CopyTec POS\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#NombreApp}"; Filename: "{app}\{#ExeNombre}"
Name: "{group}\Desinstalar {#NombreApp}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#NombreApp}"; Filename: "{app}\{#ExeNombre}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#ExeNombre}"; Description: "Abrir {#NombreApp} ahora"; Flags: nowait postinstall skipifsilent

; NOTA: al desinstalar NO se borran las ventas ni la base de datos (están en
; C:\Users\<usuario>\AppData\Roaming\CopyTec). Es a propósito: así desinstalar o reinstalar no pierde información.
