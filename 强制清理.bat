@echo off
chcp 65001 >nul
echo ========================================
echo 强制清理打包目录（管理员模式）
echo ========================================
echo.

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 需要管理员权限！
    echo 请右键点击此文件，选择"以管理员身份运行"
    pause
    exit /b 1
)

echo [1/4] 结束可能占用文件的进程...
taskkill /f /im "密码破解工具.exe" >nul 2>&1
taskkill /f /im python.exe >nul 2>&1
timeout /t 1 /nobreak >nul

echo [2/4] 等待文件释放...
timeout /t 3 /nobreak >nul

echo [3/4] 强制删除目录...
if exist "dist_new" (
    echo    正在删除 dist_new...
    takeown /f "dist_new" /r /d y >nul 2>&1
    icacls "dist_new" /grant administrators:F /t >nul 2>&1
    rmdir /s /q "dist_new" 2>nul
    if exist "dist_new" (
        echo    ⚠ 删除失败，尝试强制删除...
        rd /s /q "dist_new" 2>nul
    ) else (
        echo    ✓ 已删除 dist_new
    )
)

if exist "build" (
    echo    正在删除 build...
    takeown /f "build" /r /d y >nul 2>&1
    icacls "build" /grant administrators:F /t >nul 2>&1
    rmdir /s /q "build" 2>nul
    if exist "build" (
        rd /s /q "build" 2>nul
    ) else (
        echo    ✓ 已删除 build
    )
)

if exist "build_new" (
    echo    正在删除 build_new...
    takeown /f "build_new" /r /d y >nul 2>&1
    icacls "build_new" /grant administrators:F /t >nul 2>&1
    rmdir /s /q "build_new" 2>nul
    if exist "build_new" (
        rd /s /q "build_new" 2>nul
    ) else (
        echo    ✓ 已删除 build_new
    )
)

echo [4/4] 清理 PyInstaller 缓存...
for /d /r . %%d in (__pycache__) do @if exist "%%d" (
    takeown /f "%%d" /r /d y >nul 2>&1
    rmdir /s /q "%%d" 2>nul
)

echo.
echo ========================================
echo 清理完成！
echo ========================================
echo.
pause



