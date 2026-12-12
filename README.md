# 压缩包密码恢复工具

<p align="center">
  <b>Windows 桌面端 · 完全本地运行 · 多格式 · 多策略 · 可暂停 · 可续跑</b>
</p>

<p align="center">
  <img alt="Platform" src="https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-2ea44f">
</p>

一个用 Python 与 PyQt5 编写的压缩包 / 文档密码恢复工具。它把“密码可能是什么”拆成一条可观察、可暂停、可恢复的候选序列，再逐个交给对应格式做真实验证。所有计算都在本机完成，文件不会离开你的磁盘。

> 适用范围：恢复你本人拥有，或已获得明确授权的文件。工具本身不提供任何绕过授权的能力，破解速度完全取决于密码空间、加密算法与硬件性能。

> **使用公告（必读）**
>
> 本项目仅用于恢复你本人拥有，或已获得明确书面授权的文件。
> 不得用于未经授权访问他人文件、规避技术措施、侵犯个人信息或商业秘密、勒索、敲诈或其他违法活动。
> 完整边界见[使用公告](#使用公告)；继续使用前，请确认你的行为符合所在地法律。

---

## 目录

- [使用公告](#使用公告)
- [这个工具是什么](#这个工具是什么)
- [界面预览](#界面预览)
- [功能一览](#功能一览)
- [支持的文件类型](#支持的文件类型)
- [技术栈](#技术栈)
- [整体架构](#整体架构)
- [目录结构](#目录结构)
- [一次破解的完整流程](#一次破解的完整流程)
- [五种破解模式](#五种破解模式)
- [候选密码生成](#候选密码生成)
- [GPU 与外部引擎](#gpu-与外部引擎)
- [断点续跑与统计](#断点续跑与统计)
- [批量任务](#批量任务)
- [结果导出](#结果导出)
- [界面与交互](#界面与交互)
- [内置小工具](#内置小工具)
- [配置说明](#配置说明)
- [可选外部组件](#可选外部组件)
- [环境与安装](#环境与安装)
- [构建与打包](#构建与打包)
- [自检与测试](#自检与测试)
- [扩展指南](#扩展指南)
- [常见问题](#常见问题)
- [许可证](#许可证)

---

## 使用公告

> 本公告说明本工具的能力边界与合法使用前提，不构成法律意见，也不替代你所在国家或地区的法律法规、组织制度或专业律师意见。

### 本工具不能做什么

| 不能做的事 | 具体说明 |
| --- | --- |
| 不能破解未加密文件 | 文件没有密码时，工具没有可恢复的目标，也不会“生成”一个密码。 |
| 不能保证恢复成功 | 密码空间可能远大于可接受的计算时间；字典未收录、长度过长或字符集未知时，失败是正常结果。 |
| 不能恢复损坏、截断或伪造的文件 | 文件结构损坏、分卷缺失、头部被改写时，验证接口无法可靠判断密码，工具也不提供文件修复。 |
| 不能绕过授权或访问控制 | 不提供账号获取、令牌伪造、许可证绕过、权限提升、远程控制、网络入侵或横向移动能力。 |
| 不能用于未授权文件 | 只有你本人拥有，或已获得明确书面授权的文件，才在允许的使用范围内。 |
| 不能用于非法目的 | 包括但不限于未经授权访问他人系统或数据、侵犯个人信息、侵犯商业秘密、规避著作权技术措施、勒索、敲诈、破坏或干扰他人业务。 |
| 不能修改或修复原文件 | 工具以只读方式验证密码；7z 验证会在临时目录解压首个文件并在结束后删除，不修改原文件。 |
| 不能替代专业取证 | 不提供证据保全、哈希固化、链式保管、司法鉴定或合规审计能力。 |
| 不能保证跨平台一致 | 主要面向 Windows；不同系统、Python 版本、压缩库版本、显卡驱动可能导致行为差异。 |
| 不能提供法律或安全保证 | 工具按“现状”提供，不保证适销性、特定用途适用性、无侵权或不中断。 |

### 合法使用的前提

1. **所有权或明确授权**：文件必须归你所有，或你已取得所有者 / 管理者的明确授权；仅凭“应该可以”或口头默许，不足以构成授权。
2. **授权范围清晰**：确认授权覆盖文件范围、使用目的、使用时间、参与人员与数据处理方式。
3. **数据最小化**：只处理完成任务所必需的文件；不要批量收集、复制或留存与任务无关的数据。
4. **结果妥善处置**：恢复出的密码、报告与日志属于敏感信息，应限制访问，任务完成后按组织制度删除或归档。
5. **保留授权记录**：建议保存授权文件、任务范围、操作时间与结果处置记录，以备审计。
6. **不规避技术措施**：不得将工具用于规避著作权保护措施、访问控制、身份认证或其他技术保护手段。

### 严格禁止的用途

- 未经授权访问、复制、修改、删除他人文件、系统或数据；
- 侵犯个人信息、隐私、通信秘密、商业秘密或其他合法权益；
- 规避著作权、数据库或其他权利保护措施；
- 制作、传播或使用勒索软件、敲诈材料或其他恶意内容；
- 破坏、干扰、拒绝服务或未经授权测试他人网络与系统；
- 规避执法、监管、审计或安全管理制度；
- 将工具或其输出用于任何违反所在地法律、行政法规、部门规章或组织制度的活动。

### 法律风险提示

- 不同国家或地区对“未经授权访问”“计算机信息系统”“个人信息”“技术措施”等概念的定义不同，同一行为在不同法域可能产生不同后果。
- 即使文件归你所有，文件中可能包含他人的个人信息、商业秘密或受保护内容；处理前应确认你有相应权限。
- 将工具用于渗透测试、应急响应、取证或企业迁移时，应先取得书面授权，并遵守授权范围与数据处理要求。
- 本公告不是法律意见。如果你不确定某一行为是否合法，应停止使用并咨询具备相应资质的律师或合规人员。

### 责任与保证

- 使用者应自行确认使用行为合法，并自行承担由此产生的全部责任。
- 作者与贡献者对因使用或无法使用本工具造成的任何直接、间接、附带、特殊或后果性损失不承担责任。
- 本项目按“现状”提供，不附带任何明示或暗示的担保，包括但不限于适销性、特定用途适用性、所有权与不侵权担保。
- 本公告不构成对 MIT 许可证的修改；许可证授予的权利与义务以根目录 `LICENSE` 为准。

---

## 这个工具是什么

### 解决的问题

压缩包和办公文档的密码恢复，本质上不是“解密算法被攻破”，而是**候选密码生成 + 逐个验证**：

1. 按某种策略生成一个候选密码；
2. 用该格式真实的解密接口尝试打开文件；
3. 成功即命中，失败就取下一条。

因此工具的核心竞争力不在“神秘算法”，而在三件事：

- **候选顺序是否合理**：常见密码、年份、后缀、键盘序列、字符集组合是否排在前面；
- **验证是否可靠**：命中必须能被真实的解压 / 解密库确认，而不是“看起来像”；
- **长任务是否可控**：能否暂停、停止、保存进度、换机器继续。

本项目围绕这三点组织代码：每个格式一个独立破解器，统一由调度层路由；候选生成器支持“索引 ↔ 密码”互算；破解窗口用独立线程执行，主界面只负责展示与调度。

### 设计取舍

| 取舍 | 做法 | 原因 |
| --- | --- | --- |
| 本地优先 | 不依赖远程接口，不上传文件 | 文件内容敏感，离线更可控 |
| 纯 Python 可跑 | 无 GPU、无 Hashcat 也能完整使用 | 降低上手门槛 |
| 外部引擎可选 | Hashcat / John / OpenCL 按需接入 | 有显卡时提速，没有也不影响主流程 |
| 命中必须复验 | 外部引擎只负责“找候选”，最终由原生验证器确认 | 避免误报，保证密码在其他软件中可用 |
| 可中断 | `threading.Event` 控制暂停 / 停止 | 暴力破解可能持续很久 |
| 可恢复 | 进度文件记录当前位置与参数 | 不必每次从头开始 |
| 可扩展 | 新格式 = 新模块 + 一个路由分支 | 爱好者容易参与 |

### 它不是什么

- 不是“一键秒破”：密码长度每增加一位，组合数按字符集大小指数增长；
- 不是“万能解密”：能否恢复取决于文件实际使用的加密方式与依赖库支持范围；
- 不是“绕过权限”的工具：它只做密码猜测与验证，不修改文件、不提取密钥、不攻击他人系统。

---

## 界面预览

<p align="center">
  <img src="docs/screenshots/main-window.png" alt="压缩包密码恢复工具主界面" width="900">
</p>

<p align="center"><sub>主界面：文件选择、破解模式、参数设置、强度预估、结果与日志</sub></p>

<table>
  <tr>
    <td width="42%" align="center">
      <img src="docs/screenshots/crack-window.png" alt="破解窗口" width="360"><br>
      <sub>破解窗口：进度、速度、GPU / CPU 监控与实时日志</sub>
    </td>
    <td width="58%" align="center">
      <img src="docs/screenshots/documentation.png" alt="使用文档" width="560"><br>
      <sub>使用文档：目录导航、模式说明、参数与常见问题</sub>
    </td>
  </tr>
</table>

---

## 功能一览

| 能力 | 说明 |
| --- | --- |
| 多格式 | ZIP、RAR、7z、PDF、Word / Excel / PowerPoint |
| 五种模式 | 暴力、字典、AI 智能、混合、GPU 加速 |
| 字符集 | 23 种内置组合，覆盖数字、大小写字母、符号及其组合 |
| 掩码 | `?l` `?u` `?d` `?s` `?a`，支持固定位与变长位混合 |
| 内置词表 | 1828 条基础密码，字典模式会再叠加年份与常见后缀 |
| 外部字典 | 可加载任意 UTF-8 文本词表，一行一个密码 |
| GPU | Hashcat 优先；失败后回退原生 CUDA / OpenCL；再回退 CPU |
| 断点续跑 | `crack_progress/*.progress.json` 记录位置、字符集、长度、模式 |
| 批量任务 | 队列持久化到 `batch_queue.json`，支持 pending / processing / completed / failed |
| 结果报告 | 输出到 `crack_results/*_cracked.txt`，含文件信息、密码、强度、熵、组合数 |
| 实时反馈 | 日志、进度、速度、尝试次数、候选预览、波形面板 |
| 本地工具 | 磁盘分析、进程管理、系统信息、Base64、AES、哈希 |
| 界面 | 深色主题、系统托盘、拖拽文件、快捷键、界面缩放、新手引导 |
| 打包 | PyInstaller 目录模式 + Inno Setup 安装包脚本 |

---

## 支持的文件类型

| 扩展名 | 容器 / 加密 | 验证方式 | 备注 |
| --- | --- | --- | --- |
| `.zip` | 传统 ZipCrypto | `zipfile` 打开并读取首个文件 | 不支持 WinZip AES 的端到端验证 |
| `.rar` | RAR4 / RAR5 | `rarfile` + UnRAR | 需要可用的 `unrar.exe` / `UnRAR.exe` |
| `.7z` | 7z AES-256 | `py7zr` 实际解压首个文件 | 支持 `xxx.7z.001` 分卷 |
| `.doc` `.docx` | Office 文档加密 | `msoffcrypto-tool` 解密 | 以库能成功解密为准 |
| `.xls` `.xlsx` | Office 文档加密 | `msoffcrypto-tool` 解密 | 同上 |
| `.ppt` `.pptx` | Office 文档加密 | `msoffcrypto-tool` 解密 | 同上 |
| `.pdf` | PDF 标准加密（RC4 / AES） | `PyPDF2` 解密并读取 | 以库能成功解密为准 |

程序按**真实扩展名**选择解析器。把 `.rar` 改名成 `.zip` 不会改变文件结构，只会让解析失败，因此请保持后缀与真实格式一致。

7z 分卷的识别方式：

- 主文件名形如 `archive.7z.001`；
- 程序会把同目录下连续的 `.001`、`.002`…… 作为一组；
- 验证时以分卷入口文件交给 `py7zr` 读取。

---

## 技术栈

| 层次 | 主要技术 | 用途 |
| --- | --- | --- |
| 界面 | PyQt5 | 主窗口、破解窗口、对话框、系统托盘、多媒体 |
| 并发 | `threading`、`queue.Queue`、`QTimer` | 后台破解线程与主线程安全通信 |
| 压缩包 | `zipfile`、`rarfile`、`py7zr` | ZIP / RAR / 7z 读取与密码验证 |
| 文档 | `msoffcrypto-tool`、`PyPDF2` | Office / PDF 解密 |
| 加密原语 | `pycryptodome`、`cryptography` | AES、哈希与底层加密操作 |
| GPU | `pycuda`、`pyopencl`、`nvidia-smi` | 原生 GPU 候选生成与状态监控 |
| 外部引擎 | Hashcat、John the Ripper | 成熟的 GPU / CPU 候选搜索 |
| 数值与预测 | `numpy`、`scipy`、`scikit-learn`、`torch` | 规则计算、候选排序与实验性预测模块 |
| 系统信息 | `psutil`、`pynvml`、`GPUtil`、`wmi` | CPU、内存、磁盘、显卡温度与占用 |
| 打包 | PyInstaller、Inno Setup | 生成可分发目录与安装包 |

---

## 整体架构

```text
┌──────────────────────────────────────────────────────────────┐
│  界面层                                                       │
│  main.py                主窗口、菜单、设置、结果展示、本地工具 │
│  crack_window.py        破解窗口、日志、进度、预览、线程控制   │
│  personalization_dialog.py   个性化设置                        │
│  utils/preview_window.py     候选预览窗口                      │
│  utils/ecg_waveform.py       实时波形控件                      │
└───────────────────────────────┬──────────────────────────────┘
                                │ 参数 + 事件
┌───────────────────────────────▼──────────────────────────────┐
│  调度层                                                       │
│  crack_dispatcher          读取界面参数，决定模式与目标模块    │
│  CrackWindowManager        窗口生命周期与多窗口管理            │
│  BatchFileManager          批量队列、状态流转、持久化          │
└───────────────────────────────┬──────────────────────────────┘
                                │ (file_path, mode, params)
┌───────────────────────────────▼──────────────────────────────┐
│  策略层                                                       │
│  brute / dict / ai / hybrid / gpu                             │
│  hybrid = 字典阶段 → 暴力阶段                                  │
│  gpu    = Hashcat → 原生 GPU → CPU                             │
└───────────────────────────────┬──────────────────────────────┘
                                │ 统一 crack(...) 接口
┌───────────────────────────────▼──────────────────────────────┐
│  格式破解器层                                                 │
│  zip_cracker   rar_cracker   sevenz_cracker                   │
│  office_cracker   pdf_cracker                                 │
│  统一返回 {success, password, message}                        │
└───────────────────────────────┬──────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────┐
│  候选与加速层                                                 │
│  ordered_password_generator   索引 ↔ 密码                     │
│  ai_predictor                 规则化候选排序                  │
│  advanced_mask_engine         掩码解析与高级掩码              │
│  hashcat_engine               Hashcat 命令行封装              │
│  gpu_accelerator              CUDA / OpenCL 批量生成          │
│  john_engine                  John 适配层（实验性）            │
└───────────────────────────────┬──────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────┐
│  基础设施层                                                   │
│  config_manager   配置读写        progress_manager  进度与统计 │
│  progress_resume  断点计算        file_utils        类型与元数据│
│  password_analyzer / password_strength   强度、熵、时间估算    │
│  data_queue / performance_monitor / security_check            │
└──────────────────────────────────────────────────────────────┘
```

### 分层原则

1. **界面不直接生成密码**：界面只收集参数，交给调度层。
2. **调度不关心格式细节**：只根据扩展名选择破解器，并统一传入 `stop_event`、`pause_event`、回调函数。
3. **破解器不关心界面**：通过 `log_callback`、`progress_callback` 向外报告，便于单独测试。
4. **加速层可替换**：Hashcat、原生 GPU、CPU 生成器实现同一类“产出候选”的职责。
5. **基础设施无界面依赖**：配置、进度、分析模块可以独立导入。

---

## 目录结构

```text
archive-password-recovery/
├─ main.py                     程序入口、主窗口、菜单、调度、本地工具
├─ crack_window.py             破解窗口、工作线程、日志与进度刷新
├─ personalization_dialog.py   个性化设置对话框
├─ advanced_engine.py          根目录同名实现（历史副本，包内导入以 cracker/ 为准）
├─ build.py                    PyInstaller 打包脚本
├─ main.spec                   PyInstaller 配置
├─ installer.iss               Inno Setup 安装包脚本
├─ 安装说明.txt                安装包内显示的使用说明
├─ version.txt                 Windows 版本资源
├─ create_icon.py              图标生成脚本
├─ simple_test.py              模块加载与核心功能冒烟测试
├─ icon.ico                    应用图标
├─ requirements.txt            Python 依赖
├─ 启动程序.bat                开发环境启动
├─ 检查打包依赖.bat            打包环境检查
├─ 强制清理.bat                清理构建缓存
├─ config/
│  ├─ user_settings.json       用户配置
│  └─ guide_config.json        新手引导状态
├─ cracker/
│  ├─ __init__.py
│  ├─ constants.py             内置词表、字符集、掩码
│  ├─ ordered_password_generator.py   有序生成器与索引映射
│  ├─ ai_predictor.py          规则化候选排序
│  ├─ advanced_engine.py       高级破解引擎
│  ├─ advanced_mask_engine.py  高级掩码引擎
│  ├─ zip_cracker.py           ZIP 破解器
│  ├─ rar_cracker.py           RAR 破解器
│  ├─ sevenz_cracker.py        7z 破解器
│  ├─ office_cracker.py        Office 破解器
│  ├─ pdf_cracker.py           PDF 破解器
│  ├─ hashcat_engine.py        Hashcat 封装
│  ├─ john_engine.py           John 适配层
│  └─ gpu_accelerator.py       CUDA / OpenCL 加速
├─ utils/
│  ├─ __init__.py
│  ├─ config_manager.py        配置读写
│  ├─ progress_manager.py      进度、统计、目录管理
│  ├─ progress_resume.py       断点位置计算
│  ├─ batch_manager.py         批量队列
│  ├─ file_utils.py            类型识别、元数据、结果导出
│  ├─ data_queue.py            候选与统计的数据结构
│  ├─ password_analyzer.py     强度、熵、破解时间估算
│  ├─ password_strength.py     强度计算器
│  ├─ preview_manager.py       候选预览数据管理
│  ├─ preview_window.py        预览窗口
│  ├─ performance_monitor.py   性能监控
│  ├─ ecg_waveform.py          波形控件
│  ├─ guide_manager.py         新手引导
│  └─ security_check.py        运行环境自检
├─ docs/
│  └─ screenshots/             README 界面截图
├─ assets/                     界面资源（占位）
├─ dictionaries/               外部字典目录（占位）
├─ crack_progress/             运行时生成：进度文件
├─ crack_results/              运行时生成：结果报告
├─ crack_stats/                运行时生成：统计历史
├─ logs/                       运行时生成：日志
├─ LICENSE                     MIT
└─ README.md
```

### 核心模块速查

| 文件 | 职责 | 关键入口 |
| --- | --- | --- |
| `main.py` | 主窗口、菜单、参数收集、结果展示、批量入口、本地工具 | `SuperCrackerApp`、`crack_dispatcher`、`export_result` |
| `crack_window.py` | 破解执行窗口、线程、消息队列、日志刷新、混合与 GPU 编排 | `CrackWindow`、`LogUpdater`、`CrackWindowManager` |
| `cracker/zip_cracker.py` | ZIP 暴力 / 字典 / AI / 掩码 / GPU | `crack`、`crack_gpu_mode`、`verify_zip_password` |
| `cracker/rar_cracker.py` | RAR 暴力 / 字典 / AI / 掩码 / GPU | `crack`、`verify_rar_password` |
| `cracker/sevenz_cracker.py` | 7z 暴力 / 字典 / AI / GPU | `crack` |
| `cracker/office_cracker.py` | Office 暴力 / 字典 / AI | `crack` |
| `cracker/pdf_cracker.py` | PDF 暴力 / 字典 / AI | `crack` |
| `cracker/hashcat_engine.py` | 自动探测 Hashcat、模式映射、命令拼装、结果读取 | `HashcatEngine.crack` |
| `cracker/gpu_accelerator.py` | CUDA / OpenCL 探测、批量生成、温度与占用监控 | `GPUAccelerator` |
| `cracker/ordered_password_generator.py` | 先短后长的有序枚举、索引 ↔ 密码 | `OrderedPasswordGenerator` |
| `cracker/ai_predictor.py` | 规则化候选排序与字符集映射 | `AIPredictorEnhanced` |
| `cracker/advanced_mask_engine.py` | 掩码解析、模式分析、掩码破解 | `AdvancedMaskEngine` |
| `cracker/john_engine.py` | John the Ripper 适配（实验性，未接入主界面流程） | `crack_zip` |
| `utils/progress_manager.py` | 进度保存 / 读取 / 删除、统计历史 | `save_progress`、`load_progress` |
| `utils/progress_resume.py` | 从索引恢复生成器位置 | `generate_passwords_from_position` |
| `utils/batch_manager.py` | 批量队列与状态流转 | `BatchFileManager` |
| `utils/file_utils.py` | 文件类型、元数据、结果导出 | `detect_file_type`、`analyze_file_metadata` |
| `utils/password_analyzer.py` | 强度、熵、建议、破解时间估算 | `analyze_password_strength` |
| `utils/config_manager.py` | JSON 配置读写与默认值 | `load_config`、`set_config_value` |
| `utils/security_check.py` | 启动时运行环境自检 | `check_security` |

---

## 一次破解的完整流程

```text
用户选择文件
   │
   ▼
识别扩展名 / 读取元数据（大小、加密状态、文件数）
   │
   ▼
收集参数（模式、最小/最大长度、字符集、字典、掩码）
   │
   ▼
crack_dispatcher 路由
   │
   ├─ 普通模式 ──────────────► 对应格式的 crack()
   ├─ hybrid ───────────────► 字典阶段 → 暴力阶段
   └─ gpu ──────────────────► Hashcat → 原生 GPU → CPU
   │
   ▼
CrackWindow 启动后台线程
   │
   ├─ 生成候选密码
   ├─ 调用格式验证器
   ├─ 每 N 次回调进度
   └─ 命中 / 未命中 / 停止
   │
   ▼
message_queue + QTimer 回到主线程
   │
   ▼
展示结果 → 保存统计 → 可选导出报告
```

### 关键细节

1. **参数收集**：`main.py` 从输入框读取最小长度、最大长度、字符集、字典路径。检测到字典文件时，非混合模式会自动切换到字典模式。
2. **模式路由**：`crack_dispatcher` 根据扩展名与模式决定入口。混合与 GPU 只对 `.zip`、`.rar`、`.7z` 做特殊编排。
3. **线程模型**：`CrackWindow` 用 `threading.Thread(daemon=True)` 执行 `run_crack`；破解器通过回调写入 `queue.Queue`；窗口用 50 ms 的 `QTimer` 批量取出并更新界面。
4. **日志刷新**：`LogUpdater` 每 200 ms 合并一次日志，单次最多 500 行，避免高频刷新拖慢界面。
5. **暂停 / 停止**：`pause_event` 与 `stop_event` 是 `threading.Event`。破解器在候选循环中检查它们，暂停时以 100 ms 粒度休眠。
6. **进度回调**：不同破解器按 10 / 100 次或批次回调一次，既保证界面有反馈，又避免回调过密。
7. **命中处理**：破解器返回 `{'success': True, 'password': ...}` 后，窗口把结果送回主线程，主窗口更新结果区、写统计、发系统通知。
8. **窗口创建**：主窗口通过 `QMetaObject.invokeMethod(..., Qt.QueuedConnection)` 在主线程创建破解窗口，避免跨线程创建 Qt 控件。

---

## 五种破解模式

| 模式 | 内部 key | 候选来源 | 适用格式 | 特点 |
| --- | --- | --- | --- | --- |
| 暴力破解 | `brute` | 字符集 + 长度区间，有序枚举 | 全部 | 最通用，组合数随长度指数增长 |
| 字典破解 | `dict` | 外部词表或内置词表 | 全部 | 命中常见密码最快 |
| AI 智能 | `ai` | 规则化排序 + 有序枚举 | RAR、7z、Office、PDF | ZIP 不支持，会提示改用其他模式 |
| 混合 | `hybrid` | 先字典，后暴力 | ZIP、RAR、7z | 兼顾“常见密码”和“穷举兜底” |
| GPU 加速 | `gpu` | Hashcat → 原生 GPU → CPU | ZIP、RAR、7z | 有显卡时吞吐最高 |

### 暴力破解

按长度从短到长、同长度按字符集笛卡尔积顺序生成候选。例如字符集为 `ab`、长度为 2 时，顺序是：

```text
a, b, aa, ab, ba, bb
```

优点是覆盖完整、逻辑简单、可精确计算总组合数；缺点是无法跳过无意义组合。适合密码较短、字符集已知或范围较小的场景。

### 字典破解

两种来源：

1. **外部词表**：界面选择文件后，逐行读取、去空行、去重、排序；
2. **内置词表**：未选择外部词表时，使用 `cracker/constants.py` 中的 1828 条基础密码，并叠加：
   - 年份：2018–2026；
   - 常见后缀：`1`、`12`、`123`、`1234`、`!`、`@`、`#`、`2024`、`2025`、`2026`；
   - 常见词根：`admin`、`root`、`user`、`test`、`password`、`qwerty`、`woaini` 等。

扩展后的词表会明显大于 1828 条，具体数量可在运行日志中看到。

### AI 智能

该模式由 `AIPredictorEnhanced` 组织候选顺序，结合内置规则、字符集映射与有序生成器输出候选。它的定位是“规则驱动的候选排序”，特点如下：

- 不依赖外部模型文件，全部逻辑在 `cracker/ai_predictor.py`；
- 仍会遍历字符集与长度定义的候选空间，不会凭空缩小搜索范围；
- 候选数量很大时使用生成器模式，避免一次性构建大列表导致内存溢出；
- ZIP 的 AI 分支未实现，选择后会提示改用暴力、字典、混合或 GPU 模式。

### 混合破解

面向 ZIP / RAR / 7z 的两阶段策略：

```text
阶段 1：字典破解
   ├─ 命中 → 直接返回
   └─ 未命中
        ▼
阶段 2：暴力破解
   └─ 按字符集与长度继续枚举
```

适合“先试试常见密码，不行再穷举”的实际使用习惯。两个阶段共享同一组长度、字符集与进度参数。

### GPU 加速

面向 ZIP / RAR / 7z 的三级策略：

```text
Hashcat 可用？
   ├─ 是 → 运行 Hashcat → 读取候选 → 原生验证器严格复验
   │        ├─ 复验通过 → 成功
   │        └─ 复验失败 / 未命中 → 原生 GPU
   └─ 否 → 原生 GPU
              ├─ CUDA 可用 → CUDA 批量生成
              ├─ OpenCL 可用 → OpenCL 批量生成
              └─ 都不可用 → CPU 有序枚举
```

外部引擎只负责“更快地产出候选”，**最终是否命中仍由对应格式的原生验证器决定**。这样即使 Hashcat 的输出格式、模式或版本有差异，也不会把错误密码当成成功。

---

## 候选密码生成

### 有序生成器

`cracker/ordered_password_generator.py` 的核心能力是：

- 按“长度优先、字符集顺序”生成候选；
- 支持流式生成，避免一次性占用大量内存；
- 支持 `get_password_at_index(...)`：给定索引直接算出密码；
- 支持 `calculate_total_combinations(...)`：提前算出总组合数。

“索引 ↔ 密码”可互算，是断点续跑的基础：进度文件只保存当前位置，恢复时直接跳到该索引，不需要重新尝试前面的所有候选。

### 字符集

`cracker/constants.py` 内置 23 种字符集组合：

| 类别 | 名称 |
| --- | --- |
| 单一类 | 数字、小写字母、大写字母、字母、符号 |
| 两类组合 | 小写字母+大写字母、大写字母+小写字母、小写字母+数字、大写字母+数字、小写字母+符号、大写字母+符号、数字+小写字母、数字+大写字母、符号+小写字母、符号+大写字母 |
| 三类组合 | 小写字母+数字+大写字母、大写字母+数字+小写字母、小写字母+数字+符号、大写字母+数字+符号 |
| 四类组合 | 小写字母+数字+符号+大写字母、大写字母+数字+符号+小写字母 |
| 全量 | 全字符集、all |

其中“字母”等价于小写 + 大写；“全字符集”和“all”等价于字母 + 数字 + 符号。字符集的**排列顺序**会影响枚举顺序，例如“数字+小写字母”会先枚举数字开头的组合。

### 掩码

掩码用于描述“每一位来自哪个字符集”：

| 占位符 | 含义 |
| --- | --- |
| `?l` | 小写字母 `a-z` |
| `?u` | 大写字母 `A-Z` |
| `?d` | 数字 `0-9` |
| `?s` | 符号 |
| `?a` | 字母 + 数字 + 符号 |

示例：

```text
?l?l?l?d?d?d      → 三位小写字母 + 三位数字
?u?l?l?l?d?d      → 首字母大写，其余小写，末尾两位数字
admin?d?d?d?d     → 固定前缀 admin + 四位数字
```

掩码模式适合已经知道密码形状的场景，例如“公司名 + 年份”“姓名拼音 + 生日”。它比纯暴力更聚焦，但要求使用者对目标密码有一定了解。

### 组合数

给定字符集大小 `C`、长度区间 `[min, max]`，总组合数为：

```text
total = C^min + C^(min+1) + ... + C^max
```

例如 62 个字符、长度 1–4：

```text
62 + 62^2 + 62^3 + 62^4 = 15,200,990
```

长度每增加一位，组合数乘以字符集大小。这也是为什么“最大长度”对耗时影响极大，建议先从较短范围开始。

---

## GPU 与外部引擎

### Hashcat 集成

`cracker/hashcat_engine.py` 负责：

1. 自动探测 Hashcat；
2. 根据文件扩展名选择哈希模式；
3. 拼装命令行参数；
4. 运行并读取临时结果文件；
5. 把候选交给原生验证器复验。

#### 探测顺序

程序会依次检查：

```text
<程序目录>/bin/hashcat.exe
<程序目录>/hashcat-7.1.2/hashcat.exe
<程序目录>/tools/hashcat-7.1.2/hashcat.exe
<程序目录>/tools/hashcat/hashcat.exe
<程序目录>/_internal/hashcat-7.1.2/hashcat.exe
<程序目录>/_internal/bin/hashcat.exe
<程序目录>/_internal/tools/hashcat-7.1.2/hashcat.exe
<程序目录>/bin/hashcat-6.2.6/hashcat.exe
PATH 中的 hashcat / hashcat.exe
C:\Program Files\hashcat\hashcat.exe
```

每个候选路径都会执行 `hashcat --version` 验证，返回码为 0 才视为可用。

#### 哈希模式映射

| 扩展名 | Hashcat 模式 | 说明 |
| --- | --- | --- |
| `.zip` | `13600` | 传统 ZIP |
| `.zip` | `17200` | 检测到 AES 特征时使用 |
| `.rar` | `12500` / `13000` | RAR3 / RAR5 |
| `.7z` | `11600` | 7-Zip |
| `.pdf` | `10500` | PDF |
| `.doc` `.docx` `.xls` `.xlsx` `.ppt` `.pptx` | `9700` | Office |

#### 主要参数

```text
-m <mode>                    哈希模式
-a 0                         字典攻击
-a 3                         掩码 / 暴力攻击
-D 2                         仅使用 GPU 设备
-w 3                         工作负载配置
--status-timer=3             每 3 秒输出状态
--runtime=3600               单次运行上限（秒）
--hwmon-temp-abort=90        温度保护阈值
--gpu-temp-retain=80         温度保持阈值
--optimized-kernel-enable    启用优化内核
--potfile-disable            不读写 potfile
```

暴力模式会把字符集换算为掩码：`?d`、`?l`、`?u`、`?l?u`、`?s`、`?a`；无法识别的字符集按 `?a` 处理。长度不一致时使用 `--increment` 系列参数。

### 原生 GPU

`cracker/gpu_accelerator.py` 的探测顺序：

```text
pycuda + CUDA
   └─ 失败 → pyopencl + OpenCL
               └─ 失败 → nvidia-smi 识别设备
                           └─ 失败 → 回退 CPU 生成器
```

原生 GPU 路径的特点：

- 批量生成候选，默认批大小 10000；
- 独立监控线程读取温度与占用；
- 温度或占用过高时暂停 GPU 生成，等待后继续；
- 集成显卡没有温度传感器时使用默认值，不阻塞流程；
- GPU 不可用时自动回退 CPU 暴力枚举，功能不中断。

### John the Ripper

`cracker/john_engine.py` 提供 ZIP 的 John 适配入口，代码保留为实验性扩展。当前主界面的 GPU 模式使用 Hashcat 与原生 GPU，不依赖 John。若你希望接入 John，可在该模块中完善命令拼装与结果解析，并在调度层增加分支。

### 回退链总结

```text
GPU 模式
  ├─ Hashcat 命中 + 复验通过 → 成功
  ├─ Hashcat 不可用 / 未命中 / 复验失败
  │     └─ 原生 GPU（CUDA 或 OpenCL）
  └─ 原生 GPU 不可用
        └─ CPU 有序枚举
```

---

## 断点续跑与统计

### 进度文件

目录：`crack_progress/`

文件名：`{原文件名}.progress.json`

简化后的结构：

```json
{
  "file_path": "D:\\samples\\archive.zip",
  "file_name": "archive.zip",
  "timestamp": "2026-12-04T12:00:00",
  "current_mode": "brute",
  "current_position": 1250000,
  "total_combinations": 15200990,
  "charset": "小写字母+数字",
  "min_length": 1,
  "max_length": 6,
  "mask": "",
  "wordlist": "",
  "progress_data": {
    "mode": "brute",
    "current_position": 1250000,
    "total_combinations": 15200990
  }
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `current_position` | 当前候选索引，恢复时从这里继续 |
| `total_combinations` | 总组合数，用于计算百分比 |
| `charset` | 字符集名称 |
| `min_length` / `max_length` | 长度范围 |
| `current_mode` | 破解模式 |
| `wordlist` | 外部字典路径 |
| `mask` | 掩码表达式 |
| `timestamp` | 保存时间 |

### 保存时机

- 默认每 300 秒自动保存一次，间隔可在配置中调整；
- 点击“停止”时保存当前进度；
- 手动执行“保存进度”时立即写入；
- 写入采用“临时文件 + 原子替换”，降低中途断电导致文件损坏的概率。

### 恢复方式

1. 选择同一个文件；
2. 点击“加载进度”；
3. 程序读取 `current_position`，用 `get_password_at_index(...)` 直接跳到对应候选；
4. 日志会显示“从位置 N 继续破解”。

### 统计

目录：`crack_stats/`

文件：`crack_statistics.json`

记录最近 100 条破解历史，包含文件、模式、结果、耗时等。主界面可以查看统计并清空。

---

## 批量任务

`utils/batch_manager.py` 提供持久化队列：

```text
batch_queue.json
```

每个任务包含：

| 字段 | 说明 |
| --- | --- |
| `file_path` | 文件绝对路径 |
| `file_name` | 文件名 |
| `mode` | 破解模式 |
| `params` | 长度、字符集、字典等参数 |
| `status` | `pending` / `processing` / `completed` / `failed` |
| `result` | 成功结果 |
| `error` | 失败原因 |
| `added_at` / `started_at` / `completed_at` | 时间戳 |

状态流转：

```text
pending → processing → completed
                     └→ failed
```

主界面的“队列管理”可以添加、删除、清空任务并查看进度；批量执行时按队列顺序逐个调用破解流程。重复添加同一个待处理文件会被拒绝，避免队列中出现重复项。

---

## 结果导出

目录：`crack_results/`

文件名：`{原文件名}_cracked.txt`

报告结构：

```text
密码破解成功报告
================================================================
生成时间 / 工具版本
----------------------------------------------------------------
[文件信息]
  文件路径、文件名、文件类型、文件大小、加密状态、包含文件数
----------------------------------------------------------------
[破解结果]
  破解密码、破解时间、破解模式
----------------------------------------------------------------
[密码强度分析]
  强度等级、评分、熵值、详细建议
----------------------------------------------------------------
[破解时间估算]
  预计时间、假设速度、总组合数
```

此外，程序还会自动维护 `crack_results/auto_saved.txt`，用于保存最近的自动结果。

---

## 界面与交互

### 主界面

- 选择文件、拖拽文件、识别格式与加密状态；
- 选择模式、长度、字符集、字典、掩码；
- 开始、暂停、继续、停止；
- 查看日志、进度、速度、尝试次数；
- 查看密码强度、熵、预计破解时间；
- 打开队列管理、统计、设置、帮助与新手引导。

### 破解窗口

- 独立后台线程执行，不阻塞主界面；
- 实时日志与进度条；
- 候选预览（暴力 / AI 模式）；
- 波形面板、性能监控；
- 成功 / 失败通知与系统托盘提示。

### 快捷键

| 快捷键 | 功能 |
| --- | --- |
| `Ctrl+O` | 选择加密文件 |
| `Ctrl+S` | 保存破解进度 |
| `Ctrl+L` | 加载破解进度 |
| `Ctrl+E` | 导出破解结果 |
| `Ctrl+N` | 新建 / 重置文件选择 |
| `Ctrl+R` | 开始破解 |
| `Ctrl+P` | 暂停 / 继续 |
| `Ctrl+Q` | 停止破解 |
| `Esc` | 停止破解（运行中） |
| `F1` / `Ctrl+H` | 打开使用文档 |
| `Ctrl+?` | 快捷键帮助 |
| `Ctrl + 滚轮` | 缩放界面 |

### 其他交互

- 系统托盘：最小化后继续运行，可快速恢复窗口；
- 界面缩放：适配高 DPI 与小屏幕；
- 语音播报：可选的系统语音提示；
- 自定义音乐：通过 Qt Multimedia 播放本地音频；
- 新手引导：分步蒙层指引，首次使用更易上手；
- 个性化：首页标语、关于信息等可在配置中调整。

---

## 内置小工具

菜单“操作”下提供两组本地工具，均不依赖网络。

### 系统工具

| 工具 | 功能 |
| --- | --- |
| 磁盘空间分析 | 查看各磁盘容量、已用、可用空间 |
| 进程管理 | 查看进程列表、资源占用，可结束进程 |
| 系统信息查看 | 查看操作系统、CPU、内存、显卡等基础信息 |

### 加密工具

| 工具 | 功能 |
| --- | --- |
| Base64 编解码 | 标准 Base64 与 URL-safe Base64，二进制结果以十六进制展示 |
| AES 加解密 | AES-256-CBC；密钥不足 32 字节时右侧补零；IV 为 16 字节十六进制，留空则随机生成；PKCS#7 填充；输出 Base64 |
| 哈希生成器 | MD5、SHA-1、SHA-224、SHA-256、SHA-384、SHA-512、SHA3-256、SHA3-512、BLAKE2b；支持文本或文件 |

这些工具适合在分析密码、校验文件、处理编码时快速使用，避免再开一个外部程序。

---

## 配置说明

配置文件：`config/user_settings.json`

首次运行会自动生成；修改后重启生效。

| 分组 | 键 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `ui` | `language` | `zh` | 界面语言 |
| `ui` | `window_width` / `window_height` | `1400` / `1050` | 主窗口尺寸 |
| `ui` | `theme` | `modern` | 主题 |
| `ui` | `auto_save_logs` | `true` | 自动保存日志 |
| `ui` | `log_retention_days` | `30` | 日志保留天数 |
| `crack` | `default_mode` | `brute` | 默认模式 |
| `crack` | `default_min_length` | `1` | 默认最小长度 |
| `crack` | `default_max_length` | `11` | 默认最大长度 |
| `crack` | `default_charset` | `all` | 默认字符集 |
| `crack` | `auto_save_progress` | `true` | 自动保存进度 |
| `crack` | `auto_save_interval` | `300` | 自动保存间隔（秒） |
| `crack` | `max_concurrent_files` | `3` | 批量并发上限 |
| `advanced` | `enable_gpu` | `true` | 启用 GPU |
| `advanced` | `enable_hashcat` | `true` | 启用 Hashcat |
| `advanced` | `enable_john` | `true` | 启用 John 适配 |
| `advanced` | `thread_count` | `4` | 线程数 |
| `advanced` | `batch_size` | `1000` | 批大小 |
| `paths` | `default_dict_dir` | `dictionaries` | 默认字典目录 |
| `paths` | `default_export_dir` | `crack_results` | 默认导出目录 |
| `paths` | `last_file_path` | 空 | 上次文件路径 |
| `statistics` | `enable_stats` | `true` | 启用统计 |
| `statistics` | `auto_save_stats` | `true` | 自动保存统计 |
| `personalization` | `homepage_slogan_zh` / `_en` | 内置文案 | 首页标语 |
| `personalization` | `about_author` | `DeZai` | 关于页作者 |

---

## 可选外部组件

程序在没有外部组件时也能运行；放置后会自动启用。

| 组件 | 放置位置 | 缺失时的行为 |
| --- | --- | --- |
| Hashcat 7.1.2 | `hashcat-7.1.2/hashcat.exe` | GPU 模式回退原生 GPU |
| UnRAR | `unrar.exe` / `UnRAR.exe`，或 PATH、项目根、WinRAR 安装目录 | RAR 验证可能失败 |
| John the Ripper | `bin/john.exe` 或 `bin/john-1.9.0-jumbo-1-win64/run/john.exe` | 不影响主流程 |

Hashcat 建议从项目发布页获取 7.1.2 版本，解压后保持目录名为 `hashcat-7.1.2`。程序会自动探测多个位置，不需要手动改路径。

UnRAR 的探测顺序包括：

```text
PATH
项目根目录
WinRAR 安装目录
```

如果 RAR 破解一直提示验证失败，优先检查 `unrar.exe` 是否可执行。

---

## 环境与安装

### 环境要求

| 项目 | 要求 |
| --- | --- |
| 操作系统 | Windows 10 / 11 x64 |
| Python | 3.10 及以上 |
| 内存 | 建议 8 GB 以上 |
| 显卡 | 可选；NVIDIA / AMD / Intel 的 OpenCL 驱动 |
| 磁盘 | 预留进度、结果、日志与打包输出空间 |

### 安装依赖

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

依赖较多，首次安装可能需要几分钟。`torch` 体积较大，如果只使用基础破解功能，可以在确认 `cracker/ai_predictor.py` 与相关模块不依赖它后自行裁剪。

### 启动

```powershell
python main.py
```

也可以双击 `启动程序.bat`。

### 首次使用建议

1. 先用一个自己创建的测试压缩包验证流程；
2. 从字典模式开始，命中率通常最高；
3. 字典未命中再尝试暴力模式，长度先设为较短范围；
4. 有 NVIDIA 显卡时再尝试 GPU 模式；
5. 长任务开启自动保存，随时可以停止后续跑。

---

## 构建与打包

### PyInstaller

```powershell
python build.py
```

打包参数要点：

```text
--onedir
--windowed
--name=压缩包密码恢复工具
```

输出目录：`dist_new/`

打包脚本会自动收集：

- `dictionaries/`
- `assets/`
- `hashcat-7.1.2/`（存在时）
- `john.exe`（存在时）
- 隐藏导入模块（各破解器、引擎、工具模块）

### Inno Setup

```powershell
iscc installer.iss
```

输出目录：`installer_output/`

安装包脚本会读取 `version.txt` 中的版本信息，并附带 `README.md`、`LICENSE`、`安装说明.txt`。安装前会显示 MIT 许可证与使用说明。编译与安装可能需要管理员权限。

### 版本资源

`version.txt` 使用 PyInstaller 的 `VSVersionInfo` 格式，当前版本为 `1.1.3`。

---

## 自检与测试

### 模块冒烟测试

```powershell
python simple_test.py
```

覆盖：

- 高级破解引擎创建；
- 字符集加载；
- 文件类型识别；
- ZIP / RAR / 7z 破解器导入；
- 暂停与停止事件；
- 核心功能模块加载。

### 语法编译检查

```powershell
python -c "from pathlib import Path; fs=list(Path('.').rglob('*.py')); [compile(p.read_text(encoding='utf-8-sig'), str(p), 'exec') for p in fs]; print('COMPILE_OK', len(fs))"
```

### 无界面启动检查

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -c "import main; from PyQt5.QtWidgets import QApplication; app=QApplication([]); w=main.SuperCrackerApp(); print('WINDOW_OK'); w.close()"
```

适合在 CI 或没有桌面的环境中确认主窗口能完成初始化。

---

## 扩展指南

### 新增一种文件格式

1. 在 `cracker/` 下新建模块，例如 `foo_cracker.py`；
2. 实现统一入口：

```python
def crack(file_path, mode, log_callback, progress_callback,
          min_length=1, max_length=8, charset="all",
          mask=None, wordlist=None, progress_data=None,
          stop_event=None, pause_event=None, **kwargs):
    ...
    return {"success": True, "password": password}
```

3. 在 `crack_window.py` 的扩展名分支中导入并调用；
4. 在 `utils/file_utils.py` 的类型识别中加入扩展名；
5. 在 `main.py` 的文件选择过滤器中加入该类型；
6. 在 `simple_test.py` 中增加导入测试。

### 新增字符集

在 `cracker/constants.py` 的 `CHARSET_DICT` 中增加条目：

```python
"自定义字符集": "abc123",
```

同时检查：

- `cracker/ai_predictor.py` 中的字符集映射；
- 界面字符集下拉框的选项来源；
- Hashcat 模式的掩码映射（如需要）。

### 新增 Hashcat 模式

1. 在 `cracker/hashcat_engine.py` 的 `HASH_MODE_MAP` 中加入扩展名与模式；
2. 如需按内容判断（例如 AES 特征），在 `_detect_best_hash_mode` 中增加分支；
3. 确认原生验证器能验证该格式，否则 Hashcat 命中也会被复验拒绝；
4. 在 README 的模式表中补充说明。

### 接入新的外部引擎

建议保持“引擎只产出候选，原生验证器负责最终确认”的边界：

```text
外部引擎 → 候选密码 → 原生 verify(...) → 成功 / 失败
```

这样新增引擎不会影响命中判定，也不会引入误报。

---

## 常见问题

### 为什么破解很慢？

密码恢复是穷举式验证，速度取决于：

- 密码长度与字符集大小；
- 文件使用的加密算法（AES 通常比 ZipCrypto 慢）；
- CPU 单核性能、GPU 性能与驱动；
- 是否使用 Hashcat 等外部引擎。

先缩小长度范围、使用字典或掩码，往往比直接全字符集暴力更有效。

### 为什么 ZIP 不能选 AI 模式？

ZIP 的 AI 分支尚未实现。选择后会提示改用暴力、字典、混合或 GPU 模式。RAR、7z、Office、PDF 可以使用 AI 模式。

### 没有 Hashcat 能用 GPU 模式吗？

可以。程序会依次尝试：

```text
Hashcat → 原生 CUDA / OpenCL → CPU
```

没有 Hashcat 时，只要安装 `pycuda` 或 `pyopencl` 并有可用驱动，仍会使用原生 GPU；两者都没有时自动回退 CPU。

### RAR 一直验证失败怎么办？

检查 `unrar.exe` / `UnRAR.exe` 是否在 PATH、项目根目录或 WinRAR 安装目录中，并确认它可以独立运行。RAR5 需要较新的 UnRAR。

### 7z 分卷怎么选？

选择 `.7z.001` 入口文件。程序会识别同目录下的连续分卷，并把它们作为一组处理。

### 进度文件在哪？可以删吗？

在 `crack_progress/`。删除后对应文件将无法续跑，但不影响程序其他功能。

### 结果文件在哪？

在 `crack_results/`，文件名形如 `{原文件名}_cracked.txt`。

### 为什么报告里的“预计时间”和实际时间差很多？

报告中的时间是按固定假设速度估算的理论值，用于比较密码强度，不代表当前机器的真实速度。实际速度受算法、硬件、并发与文件结构影响。

### 支持 macOS / Linux 吗？

当前主要面向 Windows：界面、系统托盘、语音、进程管理、UnRAR 探测等均按 Windows 实现。其他平台需要自行适配。

### 会把我的文件上传吗？

不会。程序在本机读取文件、生成候选、验证密码，不包含远程上传逻辑。

---

## 许可证

本项目采用 **MIT License**。根目录 `LICENSE` 是唯一许可文本；以下正文用于阅读便利，若与 `LICENSE` 存在任何差异，以 `LICENSE` 为准。

```text
MIT License

Copyright (c) 2026 DeZai Studio

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### 许可边界

- MIT 允许使用、复制、修改、合并、发布、分发、再许可和销售本项目代码，但必须保留上述版权声明与许可声明。
- MIT 不提供任何担保；作者与版权持有人不对使用结果承担责任。
- MIT 仅适用于本项目自身代码。项目依赖的第三方组件遵循各自许可证，例如 PyQt5 采用 GPLv3 或商业许可，John the Ripper 采用 GPLv2，Hashcat 采用 MIT；具体以各组件发布页与许可证文件为准。
- 如果你分发打包后的程序，需同时满足所有第三方组件的许可证要求。若无法满足，应仅分发本项目自身代码，或替换为许可证兼容的依赖。
- 项目名称、作者标识与图标不因 MIT 许可证而授予商标权或背书权；如需使用名称或标识进行宣传，应另行取得许可。
- 使用公告是使用提示，不构成 MIT 之外的额外许可条件；如公告与 `LICENSE` 冲突，以 `LICENSE` 为准。
