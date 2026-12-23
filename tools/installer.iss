; Compile with ISCC /DBundleDir="C:\path\to\extracted\Windows-bundle" tools\installer.iss
#ifndef BundleDir
  #error Specify the full path to the extracted Windows bundle using /DBundleDir.
#endif
#ifndef AppVersion
  #define AppVersion "2.1.1"
#endif
#ifdef PreviewBuild
  #define AppExe "ReplayPreview.exe"
  #define DisplayTitle "SkillHub Replay Preview"
#else
  #define AppExe "SkillHubReplay.exe"
  #define DisplayTitle "SkillHub Replay"
#endif

[Setup]
#ifdef PreviewBuild
AppId={{33DFF272-1A30-47BA-BD5A-3CF124E84C9D}
OutputBaseFilename=SkillHub-Replay-Preview-Setup
#else
AppId={{EE8E909F-501F-42A4-B78D-F52C8B3C860D}
#endif
AppName={#DisplayTitle}
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}.0
VersionInfoProductName={#DisplayTitle}
VersionInfoProductVersion={#AppVersion}.0
VersionInfoProductTextVersion={#AppVersion}
VersionInfoDescription={#DisplayTitle} Setup
DefaultDirName={localappdata}\Programs\{#DisplayTitle}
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
UninstallDisplayName={#DisplayTitle}
OutputDir=..\dist
#ifndef PreviewBuild
OutputBaseFilename=SkillHub-Replay-{#AppVersion}-Setup
#endif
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
Name: "{userdesktop}\{#DisplayTitle}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{userprograms}\{#DisplayTitle}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Description: "Launch {#DisplayTitle}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\quick-start.txt"; Description: "Open the quick test guide"; Flags: shellexec postinstall unchecked skipifsilent nowait
