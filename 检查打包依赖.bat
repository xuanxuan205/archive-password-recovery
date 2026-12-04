@echo off
chcp 65001 >nul
echo ========================================
echo 超级压缩包密码恢复工具 - 依赖检查
echo ========================================
echo.

echo [检查] Python 版本...
python --version
if errorlevel 1 (
    echo [错误] 未检测到 Python
    pause
    exit /b 1
)

echo.
echo [检查] PyInstaller...
python -c "import PyInstaller; print('[✓] PyInstaller 版本:', PyInstaller.__version__)" 2>nul
if errorlevel 1 (
    echo [警告] PyInstaller 未安装
    echo 正在安装 PyInstaller...
    pip install pyinstaller
) else (
    echo [✓] PyInstaller 已安装
)

echo.
echo [检查] 核心依赖...
python -c "import PyQt5; print('[✓] PyQt5 已安装')" 2>nul || (echo [✗] PyQt5 未安装 && pip install PyQt5)
python -c "import psutil; print('[✓] psutil 已安装')" 2>nul || (echo [✗] psutil 未安装 && pip install psutil)
python -c "from PIL import Image; print('[✓] Pillow 已安装')" 2>nul || (echo [✗] Pillow 未安装 && pip install Pillow)

echo.
echo [检查] 文件处理依赖...
python -c "import rarfile; print('[✓] rarfile 已安装')" 2>nul || (echo [✗] rarfile 未安装 && pip install rarfile)
python -c "import py7zr; print('[✓] py7zr 已安装')" 2>nul || (echo [✗] py7zr 未安装 && pip install py7zr)
python -c "import PyPDF2; print('[✓] PyPDF2 已安装')" 2>nul || (echo [✗] PyPDF2 未安装 && pip install PyPDF2)

echo.
echo [检查] GPU 相关依赖（可选）...
python -c "import GPUtil; print('[✓] GPUtil 已安装')" 2>nul || echo [提示] GPUtil 未安装（GPU功能可能不可用）
python -c "import pynvml; print('[✓] pynvml 已安装')" 2>nul || echo [提示] pynvml 未安装（GPU功能可能不可用）

echo.
echo [检查] Windows 系统依赖...
python -c "import win32com; print('[✓] pywin32 已安装')" 2>nul || (echo [提示] pywin32 未安装（语音功能可能不可用） && pip install pywin32)
python -c "import wmi; print('[✓] wmi 已安装')" 2>nul || echo [提示] wmi 未安装（GPU监控功能可能受限）

echo.
echo [检查] 主程序文件...
if exist "main.py" (
    echo [✓] main.py 存在
    python -m py_compile main.py
    if errorlevel 1 (
        echo [错误] main.py 有语法错误
        pause
        exit /b 1
    ) else (
        echo [✓] main.py 语法检查通过
    )
) else (
    echo [错误] main.py 不存在
    pause
    exit /b 1
)

echo.
echo [检查] 打包配置文件...
if exist "main.spec" (
    echo [✓] main.spec 存在
) else (
    echo [警告] main.spec 不存在，将使用默认配置
)

echo.
echo [检查] 必要文件...
if exist "icon.ico" (
    echo [✓] icon.ico 存在
) else (
    echo [警告] icon.ico 不存在，将使用默认图标
)

if exist "version.txt" (
    echo [✓] version.txt 存在
) else (
    echo [提示] version.txt 不存在（可选）
)

echo.
echo ========================================
echo 依赖检查完成
echo ========================================
echo.
echo 提示: 如果某些依赖未安装，请运行:
echo pip install -r requirements.txt
echo.
pause

