; =====================================================================
; Inno Setup Script for ZENITH AI Assistant
; Professional Windows Installer with Desktop/Startup shortcuts,
; VC++ Redistributable detection, and clean uninstaller.
; =====================================================================

#define MyAppName "ZENITH AI Assistant"
#define EnvZenithVersion GetEnv("ZENITH_VERSION")
#if EnvZenithVersion == ""
  #define MyAppVersion "2.1.2"
#else
  #define MyAppVersion EnvZenithVersion
#endif
#define MyAppPublisher "ZENITH AI"
#define MyAppURL "https://github.com/nijamshaik/ZENITH-git"
#define MyAppExeName "ZENITH.exe"

[Setup]
AppId={{C52485F6-E718-4A3C-B937-2E89AE5E5D87}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\ZENITH AI
DefaultGroupName=ZENITH AI
AllowNoIcons=yes
OutputDir=dist\installer
OutputBaseFilename=ZENITH-Setup-v{#MyAppVersion}
SetupIconFile=assets\zenith.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startupicon"; Description: "Launch ZENITH automatically when Windows starts"; GroupDescription: "Windows Startup:"; Flags: unchecked

[Files]
; Copy all binaries and dependencies produced by PyInstaller
Source: "dist\ZENITH\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\zenith.ico"
Name: "{group}\Settings & Setup Wizard"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--setup"; IconFilename: "{app}\assets\zenith.ico"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\assets\zenith.ico"
Name: "{autostartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startupicon; IconFilename: "{app}\assets\zenith.ico"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
// Check if Microsoft Visual C++ 2015-2022 Redistributable is installed
function IsVCRedistInstalled(): Boolean;
var
  Installed: Cardinal;
begin
  Result := False;
  // Check 64-bit VC++ 2015-2022 Redistributable
  if RegQueryDWordValue(HKEY_LOCAL_MACHINE, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\X64', 'Installed', Installed) then
  begin
    Result := (Installed = 1);
  end;
  // Fallback check 32-bit if not found
  if not Result then
  begin
    if RegQueryDWordValue(HKEY_LOCAL_MACHINE, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\X86', 'Installed', Installed) then
      Result := (Installed = 1);
  end;
end;

// Pre-installation check
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  if not IsVCRedistInstalled() then
  begin
    if MsgBox('ZENITH requires the Microsoft Visual C++ 2015-2022 Redistributable for OpenCV computer vision.' + #13#10 +
              'It does not appear to be installed on your computer.' + #13#10 + #13#10 +
              'Would you like to open the official Microsoft download page?',
              mbConfirmation, MB_YESNO) = IDYES then
    begin
      ShellExec('open', 'https://aka.ms/vs/17/release/vc_redist.x64.exe', '', '', SW_SHOWNORMAL, ewNoWait, ResultCode);
    end;
  end;
end;

// Prompt user during uninstallation whether to remove biometric & settings data
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  AppDataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    AppDataDir := ExpandConstant('{userappdata}\ZENITH');
    if DirExists(AppDataDir) then
    begin
      if MsgBox('Would you like to remove your personalized face data, models, and configuration from:' + #13#10 +
                AppDataDir + ' ?' + #13#10#13#10 +
                '(Select "No" if you plan to reinstall ZENITH in the future)',
                mbConfirmation, MB_YESNO) = IDYES then
      begin
        DelTree(AppDataDir, True, True, True);
      end;
    end;
  end;
end;
