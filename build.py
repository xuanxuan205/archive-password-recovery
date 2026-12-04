
import PyInstaller.__main__
import os
import shutil
import glob
import sys
import time
import stat
import subprocess

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def build_exe():
    print("=" * 60)
    print("压缩包密码恢复工具 - 打包脚本 v1.1.3")
    print("=" * 60)
    print()
    
    print("[1/6] 清理旧的构建文件...")
    
    def force_remove_readonly(func, path, exc):
        try:
            os.chmod(path, stat.S_IWRITE)
            func(path)
        except Exception:
            pass
    
    def remove_directory_with_retry(dir_path, max_retries=3):
        for attempt in range(max_retries):
            try:
                if os.path.exists(dir_path):
                    for root, dirs, files in os.walk(dir_path):
                        for d in dirs:
                            try:
                                os.chmod(os.path.join(root, d), stat.S_IWRITE)
                            except:
                                pass
                        for f in files:
                            try:
                                os.chmod(os.path.join(root, f), stat.S_IWRITE)
                            except:
                                pass
                    
                    shutil.rmtree(dir_path, onerror=force_remove_readonly)
                    return True
                return True
            except PermissionError as e:
                if attempt < max_retries - 1:
                    print(f"  [WARN] 删除失败，等待重试 ({attempt + 1}/{max_retries}): {dir_path}")
                    time.sleep(2)
                else:
                    print(f"  [WARN] 删除失败（已重试{max_retries}次）: {dir_path}")
                    print(f"     错误: {e}")
                    print(f"     提示: 请关闭可能占用此目录的程序（如杀毒软件、文件管理器等）")
                    return False
            except Exception as e:
                print(f"  [WARN] 删除失败: {dir_path} - {e}")
                return False
        return False
    
    for dir_name in ['dist_new', 'build', 'build_new']:
        if remove_directory_with_retry(dir_name):
            print(f"  [OK] 已删除: {dir_name}")
        else:
            print(f"  [WARN] 无法删除: {dir_name}，将继续尝试打包...")
    
    print("\n[2/6] 检查必要的文件...")
    required_files = {
        'main.py': '主程序文件',
        'version.txt': '版本信息文件',
        'icon.ico': '程序图标',
    }
    
    missing_files = []
    for file_path, desc in required_files.items():
        if os.path.exists(file_path):
            print(f"  [OK] {desc}: {file_path}")
        else:
            print(f"  [FAIL] {desc}: {file_path} (缺失)")
            missing_files.append(file_path)
    
    if missing_files:
        print(f"\n[ERROR] 错误: 缺少必要文件: {', '.join(missing_files)}")
        return False
    
    print("\n  检查可选文件（新功能）...")
    optional_files = {
        'cracker/gpu_accelerator.py': 'GPU加速器模块',
    }
    for file_path, desc in optional_files.items():
        if os.path.exists(file_path):
            print(f"  [OK] {desc}: {file_path}")
        else:
            print(f"  [WARN] {desc}: {file_path} (缺失，但不影响打包)")
    
    print("\n[3/6] 准备资源文件...")
    base_dir = os.getcwd()
    
    icon_path = os.path.join(base_dir, 'icon.ico')
    if not os.path.exists(icon_path):
        icon_path = os.path.join(base_dir, 'assets', 'icon.ico')
        if not os.path.exists(icon_path):
            print("  [WARN] 警告: 未找到图标文件，将使用默认图标")
            icon_path = None
    
    version_file_path = os.path.join(base_dir, 'version.txt')
    
    dictionaries_src_path = os.path.join(base_dir, 'dictionaries')
    if os.path.exists(dictionaries_src_path):
        print(f"  [OK] 字典文件目录: {dictionaries_src_path}")
    else:
        print(f"  [WARN] 字典文件目录不存在: {dictionaries_src_path}")
    
    assets_src_path = os.path.join(base_dir, 'assets')
    if os.path.exists(assets_src_path):
        print(f"  [OK] 资源文件目录: {assets_src_path}")
    else:
        print(f"  [WARN] 资源文件目录不存在: {assets_src_path}")
        assets_src_path = None
    

    hashcat_dir_candidates = [
        os.path.join(base_dir, 'bin', 'hashcat-7.1.2'),
        os.path.join(base_dir, 'tools', 'hashcat-7.1.2'),
        os.path.join(base_dir, 'hashcat-7.1.2'),
    ]
    hashcat_dir = next((p for p in hashcat_dir_candidates if os.path.isdir(p)), None)

    hashcat_candidates = [
        os.path.join(base_dir, 'bin', 'hashcat.exe'),
        os.path.join(base_dir, 'tools', 'hashcat-7.1.2', 'hashcat.exe'),
        os.path.join(base_dir, 'hashcat-7.1.2', 'hashcat.exe'),
    ]
    hashcat_path = next((p for p in hashcat_candidates if os.path.exists(p)), None)

    john_path_in_bin = os.path.join(base_dir, 'bin', 'john.exe')
    john_run_dir = os.path.join(base_dir, 'bin', 'john-1.9.0-jumbo-1-win64', 'run')
    cygwin_dlls_dir = os.path.join(base_dir, 'bin', 'john-1.9.0-jumbo-1-win64', 'usr', 'bin')
    
    if not os.path.exists(john_path_in_bin) and os.path.exists(os.path.join(john_run_dir, 'john.exe')):
        john_path_for_pyinstaller = os.path.join(john_run_dir, 'john.exe')
    else:
        john_path_for_pyinstaller = john_path_in_bin
    
    print("\n[4/6] 构建PyInstaller参数...")
    pyinstaller_args = [
        'main.py',
        '--name=压缩包密码恢复工具',
        '--windowed',
        '--onedir',
        '--clean',
        '--noconfirm',
    ]
    
    if icon_path:
        pyinstaller_args.append(f'--icon={icon_path}')
        print(f"  [OK] 图标: {icon_path}")
    
    pyinstaller_args.append(f'--version-file={version_file_path}')
    print(f"  [OK] 版本信息: {version_file_path}")
    
    if os.path.exists(dictionaries_src_path):
        pyinstaller_args.append(f'--add-data={dictionaries_src_path}{os.pathsep}dictionaries')
        print(f"  [OK] 字典文件: {dictionaries_src_path}")
    
    if assets_src_path and os.path.exists(assets_src_path):
        pyinstaller_args.append(f'--add-data={assets_src_path}{os.pathsep}assets')
        print(f"  [OK] 资源文件: {assets_src_path}")
    
    print(f"  [INFO] config/ 目录不打包（运行时自动创建，存储用户认证信息）")
    
    if hashcat_dir and os.path.isdir(hashcat_dir):
        pyinstaller_args.append(f'--add-data={hashcat_dir}{os.pathsep}hashcat-7.1.2')
        print(f"  [OK] Hashcat整目录: {hashcat_dir}")
    elif hashcat_path and os.path.exists(hashcat_path):
        pyinstaller_args.append(f'--add-binary={hashcat_path}{os.pathsep}bin')
        print(f"  [WARN] 仅打包Hashcat可执行文件(缺少目录资源风险): {hashcat_path}")
    else:
        print("  [WARN] 未找到Hashcat可执行文件（bin/tools/根目录均未命中）")
    
    if os.path.exists(john_path_for_pyinstaller):
        pyinstaller_args.append(f'--add-binary={john_path_for_pyinstaller}{os.pathsep}bin')
        print(f"  [OK] John: {john_path_for_pyinstaller}")
    
    print("\n[5/6] 添加隐藏导入和数据文件...")
    hidden_imports = [
        'PyQt5', 'PyQt5.QtCore', 'PyQt5.QtGui', 'PyQt5.QtWidgets',
        'PyQt5.QtMultimedia', 'PyQt5.QtNetwork',
        'zipfile', 'rarfile', 'py7zr', 'msoffcrypto', 'msoffcrypto-tool',
        'PyPDF2', 'openpyxl', 'xlrd', 'xlwt', 'olefile',
        'python-docx', 'python-pptx',
        'PIL', 'PIL.Image', 'PIL.ImageTk',
        'packaging', 'packaging.version', 'packaging.specifiers',
        'numpy', 'scipy', 'scipy.sparse', 'scipy.stats',
        'pycuda', 'pycuda.driver', 'pycuda.autoinit', 'pycuda.compiler',
        'pyopencl', 'pyopencl.cl', 'pyopencl.tools',
        'GPUtil', 'pynvml',
        'wmi',
        'torch', 'torch.nn', 'torch.optim',
        'sklearn', 'scikit-learn',
        'psutil',
        'platform', 'uuid', 'hashlib', 'itertools', 'collections',
        'collections.deque',
        'functools', 'operator', 'copy', 'pickle',
        'threading', 'queue', 'json', 'time', 'os', 'sys', 'io',
        'csv',
        'subprocess', 'multiprocessing', 'multiprocessing.pool',
        'multiprocessing.dummy', 'multiprocessing.context',
        'concurrent.futures', 'concurrent.futures.thread',
        'concurrent.futures.process', 'concurrent.futures._base',
        'pkg_resources', 'setuptools', 'jaraco.text',
        'Crypto', 'Crypto.Cipher', 'Crypto.Hash', 'cryptography',
        'cryptography.hazmat', 'cryptography.hazmat.primitives',
        'utils.security_check',
        'utils.password_strength',
        'cracker.zip_cracker', 'cracker.rar_cracker', 'cracker.sevenz_cracker',
        'cracker.office_cracker', 'cracker.pdf_cracker',
        'cracker.gpu_accelerator', 'cracker.ai_predictor',
        'cracker.advanced_engine', 'cracker.advanced_mask_engine',
        'cracker.hashcat_engine', 'cracker.john_engine',
        'cracker.ordered_password_generator',
        'utils.password_analyzer', 'utils.progress_manager',
        'utils.file_utils', 'utils.config_manager', 'utils.batch_manager',
        'utils.progress_resume',
        'utils.ecg_waveform',
        'utils.performance_monitor',
        'utils.guide_manager',
        'crack_window',
        'personalization_dialog',
    ]
    
    for imp in hidden_imports:
        pyinstaller_args.append(f'--hidden-import={imp}')
    
    pyinstaller_args.append('--collect-data=setuptools')
    pyinstaller_args.append('--collect-data=jaraco.text')
    pyinstaller_args.append('--collect-all=setuptools')
    
    pyinstaller_args.append('--collect-data=pkg_resources')
    
    pyinstaller_args.append('--collect-data=PyQt5')
    pyinstaller_args.append('--collect-binaries=PyQt5')
    
    pyinstaller_args.append('--collect-data=PIL')
    
    
    pyinstaller_args.append('--collect-data=sklearn')

    pyinstaller_args.append('--collect-data=numpy')

    print(f"  [OK] 已添加 {len(hidden_imports)} 个隐藏导入")
    print(f"  [OK] 已添加数据文件收集（setuptools, jaraco.text, pkg_resources, PyQt5, PIL, sklearn, numpy）")
    
    dist_path = os.path.abspath('dist_new')
    work_path = os.path.abspath('build_new')
    spec_path = os.path.abspath('build_new')
    
    pyinstaller_args.extend([
        f'--distpath={dist_path}',
        f'--workpath={work_path}',
        f'--specpath={spec_path}',
    ])
    
    print("\n[6/6] 开始打包（这可能需要几分钟）...")
    print("=" * 60)
    
    dist_dir = os.path.join('dist_new', '压缩包密码恢复工具')
    if os.path.exists(dist_dir):
        print("提示: 检测到输出目录已存在，正在尝试清理...")
        if not remove_directory_with_retry(dist_dir, max_retries=3):
            print("\n" + "=" * 60)
            print("[WARN] 无法清理输出目录！")
            print("=" * 60)
            print("请执行以下操作之一：")
            print("1. 以管理员身份运行: 强制清理.bat")
            print("2. 手动删除 dist_new 和 build_new 目录")
            print("3. 关闭所有可能占用文件的程序后重试")
            print("=" * 60)
            return False
    
    os.makedirs(dist_path, exist_ok=True)
    os.makedirs(work_path, exist_ok=True)
    
    try:
        PyInstaller.__main__.run(pyinstaller_args)
        print("=" * 60)
        print("[OK] 打包完成！")
    except KeyboardInterrupt:
        print("\n\n[WARN] 打包被用户中断")
        return False
    except Exception as e:
        print("=" * 60)
        error_msg = str(e)
        print(f"[ERROR] 打包失败: {error_msg}")
        
        if "WinError 5" in error_msg or "拒绝访问" in error_msg or "Access denied" in error_msg:
            print("\n" + "=" * 60)
            print("访问被拒绝错误处理建议:")
            print("=" * 60)
            print("1. 关闭杀毒软件实时保护（临时）")
            print("2. 关闭可能占用文件的程序（文件管理器、IDE等）")
            print("3. 以管理员身份运行 PowerShell/CMD")
            print("4. 检查 dist_new 目录是否被其他进程占用")
            print("5. 等待几秒后重试（文件可能正在被释放）")
            print("\n可以尝试以下命令手动清理:")
            print(f"   rmdir /s /q \"{os.path.abspath('dist_new')}\"")
            print(f"   rmdir /s /q \"{os.path.abspath('build_new')}\"")
            print("=" * 60)
        
        return False
    
    print("\n[后处理] 复制John的DLL文件...")
    target_bin_dir = os.path.join('dist_new', '压缩包密码恢复工具', 'bin')
    os.makedirs(target_bin_dir, exist_ok=True)
    
    if os.path.exists(cygwin_dlls_dir):
        dll_count = 0
        for dll_file in glob.glob(os.path.join(cygwin_dlls_dir, 'cyg*.dll')):
            try:
                shutil.copy(dll_file, target_bin_dir)
                dll_count += 1
            except Exception as e:
                print(f"  [WARN] 复制DLL失败 {os.path.basename(dll_file)}: {e}")
        if dll_count > 0:
            print(f"  [OK] 已复制 {dll_count} 个Cygwin DLL文件")
    
    if os.path.exists(john_run_dir):
        dll_count = 0
        for dll_file in glob.glob(os.path.join(john_run_dir, '*.dll')):
            if os.path.isfile(dll_file):
                try:
                    shutil.copy(dll_file, target_bin_dir)
                    dll_count += 1
                except Exception as e:
                    print(f"  [WARN] 复制DLL失败 {os.path.basename(dll_file)}: {e}")
        if dll_count > 0:
            print(f"  [OK] 已复制 {dll_count} 个John DLL文件")
    
    print("\n" + "=" * 60)
    print("[OK] 打包完成！")
    print(f"输出目录: {os.path.abspath('dist_new/压缩包密码恢复工具')}")
    
    try:
        total_size = 0
        file_count = 0
        for root, dirs, files in os.walk(os.path.join('dist_new', '压缩包密码恢复工具')):
            for file in files:
                file_path = os.path.join(root, file)
                total_size += os.path.getsize(file_path)
                file_count += 1
        
        size_gb = total_size / (1024 * 1024 * 1024)
        size_mb = total_size / (1024 * 1024)
        
        print(f"文件数量: {file_count}")
        if size_gb >= 1:
            print(f"总大小: {size_gb:.2f} GB")
        else:
            print(f"总大小: {size_mb:.2f} MB")
        
        print("\n提示: 要创建压缩安装包，请运行:")
        print("  python build_installer.py")
        print("  或手动使用 Inno Setup 编译 installer.iss")
    except Exception as e:
        print(f"[WARN] 计算大小失败: {e}")
    
    print("=" * 60)
    return True

if __name__ == '__main__':
    success = build_exe()
    if not success:
        sys.exit(1)

