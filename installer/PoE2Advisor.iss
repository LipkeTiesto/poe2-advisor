#ifndef AppVersion
  #define AppVersion "0.8.1"
#endif

#define AppName "PoE2 Advisor"
#define AppExeName "PoE2Advisor.exe"
#define SourceDir "..\dist\PoE2Advisor"
#define OutputBaseFilename "PoE2Advisor-Setup-v" + AppVersion

[Setup]
AppId={{8F6C2B5E-7A4D-4E3B-9C1A-5B2E8D4F6A10}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} v{#AppVersion}
AppPublisher=LipkeTiesto
AppPublisherURL=https://github.com/LipkeTiesto/poe2-advisor
AppSupportURL=https://github.com/LipkeTiesto/poe2-advisor/issues
AppUpdatesURL=https://github.com/LipkeTiesto/poe2-advisor/releases
VersionInfoVersion={#AppVersion}.0
VersionInfoCompany=LipkeTiesto
VersionInfoDescription={#AppName} Installer
VersionInfoCopyright=Copyright (c) 2026 LipkeTiesto (MIT License)
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
VersionInfoOriginalFileName={#OutputBaseFilename}.exe
DefaultDirName={autopf}\PoE2Advisor
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename={#OutputBaseFilename}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=auto

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "ukrainian"; MessagesFile: "compiler:Languages\Ukrainian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#AppExeName}"; Flags: nowait; Check: IsInAppUpdate

[Code]
// The app updates itself with "/VERYSILENT /UPDATEPID=<its process id>" (poe2advisor/updater.py).
function OpenProcess(Access: LongWord; Inherit: BOOL; Pid: LongWord): THandle; external 'OpenProcess@kernel32.dll stdcall';
function WaitForSingleObject(Handle: THandle; Milliseconds: LongWord): LongWord; external 'WaitForSingleObject@kernel32.dll stdcall';
function CloseHandle(Handle: THandle): BOOL; external 'CloseHandle@kernel32.dll stdcall';

function UpdatePid: Integer;
begin
  Result := StrToIntDef(ExpandConstant('{param:UPDATEPID|0}'), 0);
end;

function IsInAppUpdate: Boolean;
begin
  Result := WizardSilent and (UpdatePid > 0);
end;

// v0.7.0 and v0.7.1 pass /SILENT, which still shows the progress window. Inno Setup ignores
// Hide and off-screen positions there, but an empty borderless window is not visible.
procedure InitializeWizard;
begin
  if UpdatePid > 0 then
  begin
    WizardForm.BorderStyle := bsNone;
    WizardForm.ClientWidth := 0;
    WizardForm.ClientHeight := 0;
  end;
end;

function InitializeSetup: Boolean;
var
  Handle: THandle;
begin
  Result := True;
  if UpdatePid > 0 then
  begin
    Handle := OpenProcess($00100000 { SYNCHRONIZE }, False, UpdatePid);
    if Handle <> 0 then
    begin
      WaitForSingleObject(Handle, 15000);
      CloseHandle(Handle);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'PoE2Advisor');
  end;
end;
