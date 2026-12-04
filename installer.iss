#define AppName "压缩包密码恢复工具"
#define AppVersion "1.1.3"
#define AppPublisher "DeZai Studio"
#define AppExeName "压缩包密码恢复工具.exe"
#define SourceDir "dist_new\压缩包密码恢复工具"
#define OutputDir "installer_output"
#define OutputBaseFilename "压缩包密码恢复工具_v1.1.3_安装包"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/xuanxuan205/archive-password-recovery
AppSupportURL=https://github.com/xuanxuan205/archive-password-recovery/issues
AppUpdatesURL=https://github.com/xuanxuan205/archive-password-recovery/releases
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
AllowNoIcons=yes
AllowRootDirectory=no
DisableDirPage=no
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
LicenseFile=LICENSE
InfoBeforeFile=安装说明.txt
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableReadyPage=no
DisableFinishedPage=no
SetupLogging=yes
ShowComponentSizes=yes
VersionInfoVersion=1.1.3.0
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} 安装程序
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
CompressionThreads=auto
LZMAUseSeparateProcess=yes
LZMADictionarySize=64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "安装说明.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon; IconFilename: "{app}\{#AppExeName}"

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
function InitializeSetup(): Boolean;
var
  UninstallString: String;
  ResultCode: Integer;
begin
  Result := True;
  if RegQueryStringValue(HKEY_LOCAL_MACHINE,
    'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}_is1',
    'UninstallString', UninstallString) then
  begin
    if SuppressibleMsgBox('检测到已安装的版本，是否卸载旧版本后继续安装？', mbConfirmation, MB_YESNO, IDYES) = IDYES then
    begin
      UninstallString := RemoveQuotes(UninstallString);
      Exec(UninstallString, '/SILENT', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpFinished then
  begin
    WizardForm.FinishedLabel.Caption :=
      '压缩包密码恢复工具 v1.1.3 已成功安装！' + #13#10 + #13#10 +
      '安装位置：' + ExpandConstant('{app}') + #13#10 + #13#10 +
      '功能说明：' + #13#10 +
      '• 支持 ZIP / 7Z / RAR 等常见加密压缩文件' + #13#10 +
      '• 支持暴力、字典、掩码、AI、混合、GPU 加速等模式' + #13#10 +
      '• 支持分卷模式（如 7z.001）与进度恢复' + #13#10 +
      '• 支持本地调用 Hashcat / John（需自行放置对应程序）' + #13#10 +
      '• 支持 GPU 诊断导出与本地工具' + #13#10 +
      '• 纯本地离线运行，所有功能在本机完成' + #13#10 + #13#10 +
      '重要提示：' + #13#10 +
      '本工具仅用于恢复本人或已获得明确授权的文件密码。' + #13#10 +
      '使用前请阅读安装目录中的 README.md 与 LICENSE。';
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    CreateDir(ExpandConstant('{app}\config'));
    CreateDir(ExpandConstant('{app}\crack_progress'));
    CreateDir(ExpandConstant('{app}\crack_results'));
    CreateDir(ExpandConstant('{app}\crack_stats'));
    CreateDir(ExpandConstant('{app}\dictionaries'));
    CreateDir(ExpandConstant('{app}\logs'));
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    if SuppressibleMsgBox('是否删除所有用户数据（包括恢复进度、统计信息、日志等）？' + #13#10 + #13#10 +
              '注意：删除后无法恢复！', mbConfirmation, MB_YESNO, IDNO) = IDYES then
    begin
      DelTree(ExpandConstant('{app}\crack_progress'), True, True, True);
      DelTree(ExpandConstant('{app}\crack_results'), True, True, True);
      DelTree(ExpandConstant('{app}\crack_stats'), True, True, True);
      DelTree(ExpandConstant('{app}\logs'), True, True, True);
    end;
  end;
end;
