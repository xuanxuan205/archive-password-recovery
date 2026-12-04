# 压缩包密码恢复工具

Windows 桌面端压缩包与文档密码恢复工具，支持 ZIP、RAR、7z、PDF、Office 文件，提供字典、掩码、暴力、规则组合和 GPU 加速等模式。

## 功能

- ZIP、RAR、7z、PDF、Office 文档密码恢复
- 字典攻击、暴力攻击、掩码攻击、规则组合
- Hashcat / John the Ripper / OpenCL 加速
- 断点续跑、批量任务、进度保存
- 密码强度分析、结果导出、操作日志
- 中文界面，支持个性化设置

## 环境要求

- Windows 10 / 11 x64
- Python 3.10 及以上
- 可选：NVIDIA / AMD / Intel OpenCL 驱动
- 可选：Hashcat 7.1.2

## 安装

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 运行

```powershell
python main.py
```

也可以双击 `启动程序.bat`。

## Hashcat（可选）

从 Hashcat 官方发布页下载 7.1.2 版本，解压到项目根目录，并保持目录名为 `hashcat-7.1.2`。没有该目录时，程序仍可使用纯 Python 与 OpenCL 模式。

## 构建

```powershell
python build.py
```

安装包使用 Inno Setup 编译 `installer.iss`。

## 目录说明

| 目录 / 文件 | 说明 |
| --- | --- |
| `main.py` | 程序入口与主窗口 |
| `crack_window.py` | 破解进度窗口 |
| `cracker/` | ZIP、RAR、7z、PDF、Office 破解器与加速引擎 |
| `utils/` | 配置、进度、文件分析、队列等工具 |
| `config/` | 默认配置 |
| `dictionaries/` | 字典文件目录 |
| `assets/` | 图标与界面资源 |
| `build.py` / `main.spec` | PyInstaller 构建 |
| `installer.iss` | Inno Setup 安装包脚本 |

## 合规使用

本工具仅用于恢复你本人拥有或已获得明确授权的文件。请遵守当地法律法规，不得用于未经授权的访问。

## 许可证

MIT License，详见 `LICENSE`。
