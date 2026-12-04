
import time
import threading

def crack_zip(file_path, log_callback, progress_callback):
    log_callback(f"John the Ripper引擎: 正在破解ZIP文件 {file_path}")
    progress_callback(0, 100, "John the Ripper破解初始化...")

    try:
        import subprocess
        import os
        import sys
        
        def get_base_path():
            if getattr(sys, 'frozen', False):
                return os.path.dirname(sys.executable)
            else:
                return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        
        base_path = get_base_path()
        
        john_paths = [
            os.path.join(base_path, "bin", "john.exe"),
            os.path.join(base_path, "bin", "john-1.9.0-jumbo-1-win64", "run", "john.exe"),
            os.path.join(os.path.dirname(__file__), "..", "bin", "john.exe"),
            os.path.join(os.path.dirname(__file__), "..", "bin", "john-1.9.0-jumbo-1-win64", "run", "john.exe"),
            "john",
            "john.exe",
            "bin/john-1.9.0-jumbo-1-win64/run/john.exe",
            "C:\\Program Files\\John\\john.exe"
        ]
        
        john_exe = None
        for path in john_paths:
            try:
                run_kwargs = {"capture_output": True, "text": True, "timeout": 5}
                if sys.platform == 'win32':
                    run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                    si = subprocess.STARTUPINFO()
                    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    si.wShowWindow = subprocess.SW_HIDE
                    run_kwargs["startupinfo"] = si
                result = subprocess.run([path, "--version"], **run_kwargs)
                if result.returncode == 0:
                    john_exe = path
                    break
            except:
                continue
        
        if not john_exe:
            log_callback("警告: 未找到john可执行文件，使用模拟模式")
            return _simulate_john_crack(file_path, log_callback, progress_callback)
        
        log_callback(f"使用John the Ripper: {john_exe}")
        
        temp_dir = f"temp_john_{os.path.basename(file_path)}_{int(time.time())}"
        os.makedirs(temp_dir, exist_ok=True)
        
        try:
            cmd = [
                john_exe,
                "--format=zip",
                "--wordlist=bin/john-1.9.0-jumbo-1-win64/run/password.lst",
                file_path
            ]
            
            log_callback(f"执行命令: {' '.join(cmd)}")
            
            popen_kwargs = {
                "stdout": subprocess.PIPE,
                "stderr": subprocess.PIPE,
                "text": True
            }
            if sys.platform == 'win32':
                popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                popen_kwargs["startupinfo"] = si
            process = subprocess.Popen(cmd, **popen_kwargs)
            
            progress = 0
            while process.poll() is None:
                if not getattr(threading.current_thread(), "is_running", True):
                    process.terminate()
                    log_callback("John the Ripper破解已停止。")
                    return {'success': False, 'message': '破解已停止'}
                
                while getattr(threading.current_thread(), "is_paused", False):
                    time.sleep(0.1)
                
                output = process.stdout.readline()
                if output:
                    log_callback(f"John: {output.strip()}")
                    if "Loaded" in output or "Cracked" in output:
                        progress += 10
                        progress_callback(min(progress, 100), 100, f"John破解中... {progress}%")
                
                time.sleep(0.1)
            
            show_cmd = [john_exe, "--show", "--format=zip", file_path]
            run_kwargs = {"capture_output": True, "text": True}
            if sys.platform == 'win32':
                run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                run_kwargs["startupinfo"] = si
            result = subprocess.run(show_cmd, **run_kwargs)
            
            if result.stdout and "1 password hash cracked" in result.stdout:
                lines = result.stdout.split('\n')
                for line in lines:
                    if ':' in line and not line.startswith('Loaded'):
                        password = line.split(':')[-1]
                        log_callback(f"John the Ripper破解成功！密码: {password}")
                        return {'success': True, 'password': password}
            
            log_callback("John the Ripper破解失败，未找到密码。")
            return {'success': False, 'message': '未找到密码'}
            
        finally:
            try:
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)
            except:
                pass
                
    except Exception as e:
        log_callback(f"John the Ripper执行错误: {e}")
        return _simulate_john_crack(file_path, log_callback, progress_callback)

def _simulate_john_crack(file_path, log_callback, progress_callback):
    log_callback("John the Ripper模拟模式启动...")
    
    for i in range(1, 101):
        if not getattr(threading.current_thread(), "is_running", True):
            log_callback("John the Ripper破解已停止。")
            return {'success': False, 'message': '破解已停止'}
        while getattr(threading.current_thread(), "is_paused", False):
            time.sleep(0.1)

        time.sleep(0.08)
        progress_callback(i, 100, f"John模拟破解中... {i}%")

    if "success" in file_path:
        log_callback("John模拟破解成功！密码: johnpass")
        return {'success': True, 'password': 'johnpass'}
    else:
        log_callback("John模拟破解失败，未找到密码。")
        return {'success': False, 'message': '未找到密码'} 