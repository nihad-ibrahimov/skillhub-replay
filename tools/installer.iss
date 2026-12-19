; Compile with ISCC /DBundleDir="C:\path\to\extracted\Windows-bundle" tools\installer.iss
#ifndef BundleDir
  #error Specify the full path to the extracted Windows bundle using /DBundleDir.
#endif
#ifndef AppVersion
  #define AppVersion "1.8.0"
#endif
#define AppExe "SkillHubReplay.exe"

[Setup]
AppId={{EE8E909F-501F-42A4-B78D-F52C8B3C860D}
AppName=SkillHub Replay
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}.0
VersionInfoProductName=SkillHub Replay
VersionInfoProductVersion={#AppVersion}.0
VersionInfoProductTextVersion={#AppVersion}
VersionInfoDescription=SkillHub Replay Setup
DefaultDirName={localappdata}\Programs\SkillHub Replay
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=no
WizardStyle=modern
SetupIconFile=..\docs\app.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName=SkillHub Replay
OutputDir=..\dist
OutputBaseFilename=SkillHub-Replay-{#AppVersion}-Setup
Compression=lzma2/fast
SolidCompression=yes
RestartApplications=no

[Files]
Source: "{#BundleDir}\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#BundleDir}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs
Source: "{#BundleDir}\.models\*.onnx"; DestDir: "{app}\.models"; Flags: ignoreversion
Source: "{#BundleDir}\.models\*.json"; DestDir: "{app}\.models"; Flags: ignoreversion
Source: "{#BundleDir}\notices\*"; DestDir: "{app}\notices"; Flags: ignoreversion recursesubdirs
Source: "{#BundleDir}\demo\*"; DestDir: "{app}\demo"; Flags: ignoreversion recursesubdirs
Source: "{#BundleDir}\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs
Source: "quick-start.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userdesktop}\SkillHub Replay"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{userprograms}\SkillHub Replay"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Description: "Launch SkillHub Replay"; Flags: nowait postinstall skipifsilent
Filename: "{app}\quick-start.txt"; Description: "Open the quick test guide"; Flags: shellexec postinstall unchecked skipifsilent nowait
