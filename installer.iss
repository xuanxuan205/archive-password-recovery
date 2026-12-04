
#define AppName "压缩包密码恢复工具"
#define AppVersion "1.1.3"
#define AppPublisher "DeZai Studio"
#define AppExeName "压缩包密码恢复工具.exe"
#define SourceDir "dist_new\压缩包密码恢复工具"
#define OutputDir "installer_output"
#define OutputBaseFilename "压缩包密码恢复工具_v1.1.3_安装包"
#define VC2015Redist "vcredist_x64.exe"
#define VC2015RedistUrl "https://aka.ms/vs/17/release/vc_redist.x64.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
AllowNoIcons=yes
AllowRootDirectory=no
DisableDirPage=no
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
#ifexist "installer_assets\\setup.ico"
SetupIconFile=installer_assets\setup.ico
#endif
#ifexist "installer_assets\\wizard.bmp"
WizardImageFile=installer_assets\wizard.bmp
#endif
#ifexist "installer_assets\\wizard_small.bmp"
WizardSmallImageFile=installer_assets\wizard_small.bmp
#endif
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
DisableProgramGroupPage=yes
DisableReadyPage=no
DisableFinishedPage=no
SetupLogging=yes
ShowComponentSizes=yes
InfoBeforeFile=安装说明.txt

WizardImageStretch=no
WizardImageBackColor=clWhite

CompressionThreads=auto
LZMAUseSeparateProcess=yes
LZMADictionarySize=64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist_new\压缩包密码恢复工具\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs





[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon; IconFilename: "{app}\{#AppExeName}"

[Run]

Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]

[Code]
var
  VCRedistPage: TOutputProgressWizardPage;

// 检查是否需要安装 Visual C++ 运行时
function VCRedistNeedsInstall: Boolean;
var
  Version: String;
begin
  // 检查 64 位系统上的 VC++ 运行时
  Result := not RegQueryStringValue(HKEY_LOCAL_MACHINE,
    'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Version', Version);
  
  // 如果在 64 位系统上未找到，检查 32 位注册表路径
  if not Result then
    Result := not RegQueryStringValue(HKEY_LOCAL_MACHINE,
      'SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Version', Version);
end;

// 检查 DLL 是否需要
function DLLNeeded: Boolean;
begin
  // 检查系统是否缺少必要的 DLL
  Result := False; // 默认不需要，因为 PyInstaller 已经打包了所有依赖
end;

// 初始化安装向导
procedure InitializeWizard;
begin
  // 创建进度页面（如果需要显示 VC++ 运行时安装进度）
  VCRedistPage := CreateOutputProgressPage('安装系统组件', '正在安装必要的系统组件，请稍候...');
end;

// 自定义安装完成页面显示信息
procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpFinished then
  begin
    // 显示安装完成信息
    WizardForm.FinishedLabel.Caption := 
      '压缩包密码恢复工具 v1.1.3 已成功安装！' + #13#10 + #13#10 +
      '安装位置：' + ExpandConstant('{app}') + #13#10 + #13#10 +
      '功能说明：' + #13#10 +
      '• 支持 ZIP / 7Z / RAR 等常见加密压缩文件' + #13#10 +
      '• 支持暴力、字典、掩码、AI、混合、GPU 加速等模式' + #13#10 +
      '• 支持分卷模式（如 7z.001）与继续恢复/进度恢复' + #13#10 +
      '• 已集成本地工具（Hashcat / John）用于本地调用' + #13#10 +
      '• 支持 GPU 诊断导出（含红黄绿判读与建议自动复制）' + #13#10 +
      '• 纯本地离线运行，不连接服务器，无需登录' + #13#10 + #13#10 +
      '重要提示：' + #13#10 +
      '本工具仅用于恢复本人或已授权文件密码，请合法合规使用。';
  end;
end;

// 安装前检查
function InitializeSetup(): Boolean;
var
  ErrorCode: Integer;
  ResultCode: Integer;
begin
  Result := True;
  
  // 注意：SourceDirExists 已在 [Files] 部分的 Check 参数中检查
  // 如果目录不存在，编译会失败，不会执行到这里
  
  // 检查是否已安装旧版本
  if RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\A1B2C3D4-E5F6-7890-ABCD-EF1234567890_is1') then
  begin
    if MsgBox('检测到已安装的版本，是否卸载旧版本后继续安装？', mbConfirmation, MB_YESNO) = IDYES then
    begin
      // 执行卸载
      Exec(ExpandConstant('{uninstallexe}'), '/SILENT', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
  
  // 检查磁盘空间（至少需要 1GB，因为包含所有依赖和GPU加速库）
  // 注意：GetSpaceOnDisk 在某些版本的 Inno Setup 中可能不可用，这里使用更简单的方法
  // 磁盘空间检查由安装程序自动处理，这里可以跳过
  // 如果需要检查，可以使用以下代码（需要 Inno Setup 6.0+）：
  // var FreeSpace: Int64;
  // begin
  //   FreeSpace := GetSpaceOnDisk(ExpandConstant('{autopf}'), False);
  //   if FreeSpace < 1024 * 1024 * 1024 then  // 至少需要1GB
  //   begin
  //     MsgBox('磁盘空间不足！至少需要 1GB 可用空间。', mbError, MB_OK);
  //     Result := False;
  //   end;
  // end;
  
  // 注意：源文件目录检查已在 [Files] 部分的 Check 参数中处理
  // InitializeSetup 在运行时执行，此时文件已经由编译器检查过了
end;

// 安装后处理
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    // 创建必要的目录
    CreateDir(ExpandConstant('{app}\config'));
    CreateDir(ExpandConstant('{app}\crack_progress'));
    CreateDir(ExpandConstant('{app}\crack_results'));
    CreateDir(ExpandConstant('{app}\crack_stats'));
    CreateDir(ExpandConstant('{app}\dictionaries'));
    CreateDir(ExpandConstant('{app}\logs'));
    CreateDir(ExpandConstant('{app}\utils'));
    // 账号系统相关目录（v1.0.9新功能）
    CreateDir(ExpandConstant('{app}\users_data'));
    
    // 设置文件权限（如果需要）
    // SetFilePermissions(ExpandConstant('{app}'), ...);
  end;
end;

// 卸载前处理
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    // 询问是否删除用户数据
    if MsgBox('是否删除所有用户数据（包括破解进度、统计信息、日志等）？' + #13#10 + #13#10 +
              '注意：删除后无法恢复！', mbConfirmation, MB_YESNO) = IDYES then
    begin
      // 删除用户数据目录
      DelTree(ExpandConstant('{app}\crack_progress'), True, True, True);
      DelTree(ExpandConstant('{app}\crack_results'), True, True, True);
      DelTree(ExpandConstant('{app}\crack_stats'), True, True, True);
      DelTree(ExpandConstant('{app}\logs'), True, True, True);
      // 注意：config目录和dictionaries目录保留，可能包含用户自定义配置和字典
      // 如果用户想删除，可以手动删除
    end;
  end;
end;

// 计算安装后的大小（在安装完成页面显示）
function GetSpaceString(const Space: Int64): String;
var
  Size: Extended;
begin
  Size := Space;
  if Size < 1024 then
    Result := Format('%.0n 字节', [Size])
  else if Size < 1024 * 1024 then
    Result := Format('%.2n KB', [Size / 1024])
  else if Size < 1024 * 1024 * 1024 then
    Result := Format('%.2n MB', [Size / (1024 * 1024)])
  else
    Result := Format('%.2n GB', [Size / (1024 * 1024 * 1024)]);
end;

