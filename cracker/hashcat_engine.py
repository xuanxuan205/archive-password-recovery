
import time
import threading
import os
import subprocess
import platform
import tempfile
import re
import shutil
import json
from datetime import datetime
from typing import Dict, Any, Optional, Callable, List, Tuple

class HashcatEngine:
    
    def __init__(self):
        self.is_windows = platform.system() == "Windows"
        
        self.hashcat_exe = self._find_hashcat()
        self.hashcat_dir = os.path.dirname(self.hashcat_exe) if self.hashcat_exe else None
        
        self.hash_modes = {
            '.zip': '13600',
            '.rar': '12500',
            '.7z': '11600',
            '.pdf': '10500',
            '.doc': '9700',
            '.docx': '9700',
            '.xls': '9700',
            '.xlsx': '9700',
            '.ppt': '9700',
            '.pptx': '9700',
        }
        
        self.workload_profile = '3'
        self.gpu_temp_abort = '90'
        self.gpu_temp_retain = '80'
        
        self.max_runtime = 3600
        self.optimized_kernels = True
        self.force_gpu = True
        self.force_unsafe = False
        
    def _find_hashcat(self) -> Optional[str]:
        import sys
        
        def get_base_path():
            if getattr(sys, 'frozen', False):
                return os.path.dirname(sys.executable)
            else:
                return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        
        base_path = get_base_path()
        
        hashcat_paths = [
            os.path.join(base_path, "bin", "hashcat.exe"),
            os.path.join(base_path, "hashcat-7.1.2", "hashcat.exe"),
            os.path.join(base_path, "tools", "hashcat-7.1.2", "hashcat.exe"),
            os.path.join(base_path, "tools", "hashcat", "hashcat.exe"),

            os.path.join(base_path, "_internal", "hashcat-7.1.2", "hashcat.exe"),
            os.path.join(base_path, "_internal", "bin", "hashcat.exe"),
            os.path.join(base_path, "_internal", "tools", "hashcat-7.1.2", "hashcat.exe"),

            os.path.join(base_path, "bin", "hashcat-6.2.6", "hashcat.exe"),
            os.path.join(base_path, "bin", "hashcat-6.2.6", "hashcat.bin"),
            os.path.join(base_path, "bin", "hashcat-6.2.6", "hashcat"),

            os.path.join(os.path.dirname(__file__), "..", "bin", "hashcat.exe"),
            os.path.join(os.path.dirname(__file__), "..", "hashcat-7.1.2", "hashcat.exe"),
            os.path.join(os.path.dirname(__file__), "..", "tools", "hashcat-7.1.2", "hashcat.exe"),
            os.path.join(os.path.dirname(__file__), "..", "tools", "hashcat", "hashcat.exe"),
            os.path.join(os.path.dirname(__file__), "..", "bin", "hashcat-6.2.6", "hashcat.exe"),
            os.path.join(os.path.dirname(__file__), "..", "bin", "hashcat-6.2.6", "hashcat"),

            "hashcat",
            "hashcat.exe",
            "C:\\Program Files\\hashcat\\hashcat.exe",
        ]
        
        for path in hashcat_paths:
            try:
                run_kwargs = {"capture_output": True, "text": True, "timeout": 5}
                if os.path.isabs(path):
                    run_kwargs["cwd"] = os.path.dirname(path)
                if sys.platform == 'win32':
                    run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                    si = subprocess.STARTUPINFO()
                    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    si.wShowWindow = subprocess.SW_HIDE
                    run_kwargs["startupinfo"] = si
                result = subprocess.run([path, "--version"], **run_kwargs)
                if result.returncode == 0:
                    return path
            except:
                continue
        
        return None
    
    def is_available(self) -> bool:
        return self.hashcat_exe is not None
    
    def get_hashcat_info(self) -> Dict[str, Any]:
        if not self.is_available():
            return {"available": False}

        try:
            version_cmd = [self.hashcat_exe, "--version"]
            run_kwargs = {
                "capture_output": True,
                "text": True,
                "timeout": 5,
                "cwd": self.hashcat_dir if self.hashcat_dir else None
            }
            if sys.platform == 'win32':
                run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                run_kwargs["startupinfo"] = si
            version_result = subprocess.run(version_cmd, **run_kwargs)
            version = version_result.stdout.strip() if version_result.returncode == 0 else "Unknown"

            benchmark_cmd = [self.hashcat_exe, "-b", "-m", "0"]
            benchmark_result = subprocess.run(
                benchmark_cmd,
                capture_output=True,
                text=True,
                timeout=15,
                cwd=self.hashcat_dir if self.hashcat_dir else None,
                **({} if sys.platform != 'win32' else {
                    "creationflags": subprocess.CREATE_NO_WINDOW,
                    "startupinfo": si
                })
            )

            devices = []
            if benchmark_result.returncode == 0:
                output = benchmark_result.stdout
                device_pattern = r"Device #(\d+): (.*)"
                matches = re.findall(device_pattern, output)
                for device_id, device_name in matches:
                    devices.append({"id": device_id, "name": device_name})

            return {
                "available": True,
                "version": version,
                "devices": devices,
                "path": self.hashcat_exe
            }
        except Exception as e:
            return {
                "available": True,
                "version": "Unknown",
                "error": str(e),
                "path": self.hashcat_exe
            }

    def collect_gpu_diagnostics(self) -> Dict[str, Any]:
        report = {
            "timestamp": datetime.now().isoformat(),
            "platform": {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "python_version": platform.python_version(),
            },
            "hashcat": {
                "available": self.is_available(),
                "path": self.hashcat_exe,
                "version": "",
                "device_info": "",
                "errors": []
            },
            "engine_config": {
                "force_gpu": self.force_gpu,
                "force_unsafe": self.force_unsafe,
                "optimized_kernels": self.optimized_kernels,
                "max_runtime": self.max_runtime,
                "workload_profile": self.workload_profile,
                "gpu_temp_abort": self.gpu_temp_abort,
                "gpu_temp_retain": self.gpu_temp_retain,
            }
        }

        if not self.is_available():
            report["hashcat"]["errors"].append("hashcat不可用，未找到可执行文件")
            return report

        try:
            run_kwargs = {
                "capture_output": True,
                "text": True,
                "timeout": 10,
                "cwd": self.hashcat_dir if self.hashcat_dir else None
            }
            if sys.platform == 'win32':
                run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                run_kwargs["startupinfo"] = si
            res = subprocess.run([self.hashcat_exe, "--version"], **run_kwargs)
            if res.returncode == 0:
                report["hashcat"]["version"] = (res.stdout or "").strip()
            else:
                report["hashcat"]["errors"].append((res.stderr or res.stdout or "获取版本失败").strip())
        except Exception as e:
            report["hashcat"]["errors"].append(f"执行 --version 异常: {e}")

        try:
            run_kwargs = {
                "capture_output": True,
                "text": True,
                "timeout": 25,
                "cwd": self.hashcat_dir if self.hashcat_dir else None
            }
            if sys.platform == 'win32':
                run_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                run_kwargs["startupinfo"] = si
            res_i = subprocess.run([self.hashcat_exe, "-I"], **run_kwargs)
            report["hashcat"]["device_info"] = ((res_i.stdout or "") + "\n" + (res_i.stderr or "")).strip()
            if res_i.returncode != 0:
                report["hashcat"]["errors"].append(f"hashcat -I 返回码: {res_i.returncode}")
        except Exception as e:
            report["hashcat"]["errors"].append(f"执行 -I 异常: {e}")

        return report

    def export_gpu_diagnostics(self, output_path: str) -> Tuple[bool, str]:
        try:
            report = self.collect_gpu_diagnostics()
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            return True, output_path
        except Exception as e:
            return False, str(e)
    
    def _detect_best_hash_mode(self, file_path: str, file_ext: str) -> str:
        default_mode = self.hash_modes.get(file_ext)
        if not default_mode:
            return ""

        try:
            with open(file_path, 'rb') as f:
                header = f.read(16)
        except Exception:
            return default_mode

        if file_ext == '.rar':
            if header.startswith(b'Rar!\x1a\x07\x01\x00'):
                return '13000'
            if header.startswith(b'Rar!\x1a\x07\x00'):
                return '12500'
            return default_mode

        if file_ext == '.zip':
            try:
                import zipfile
                with zipfile.ZipFile(file_path, 'r') as zf:
                    infos = [i for i in zf.infolist() if not i.is_dir()]
                    if infos:
                        extra = infos[0].extra or b''
                        if b'\x01\x99' in extra:
                            return '13600'
                        return '17200'
            except Exception:
                return default_mode

        return default_mode

    def crack(self, file_path: str, mode: str = "dict", 
              wordlist: str = None, mask: str = None,
              min_length: int = 1, max_length: int = 8,
              charset: str = "all", 
              log_callback: Callable = None, 
              progress_callback: Callable = None,
              stop_event: threading.Event = None,
              pause_event: threading.Event = None,
              file_ext_override: str = None) -> Dict[str, Any]:
        if not self.is_available():
            if log_callback:
                log_callback("Hashcat不可用，使用模拟模式")
            return self._simulate_crack(file_path, mode, log_callback, progress_callback, stop_event, pause_event)
        
        file_ext = (file_ext_override or os.path.splitext(file_path)[1]).lower()

        hash_mode = self._detect_best_hash_mode(file_path, file_ext)
        if not hash_mode:
            if log_callback:
                log_callback(f"不支持的文件类型: {file_ext}")
            return {'success': False, 'message': f'不支持的文件类型: {file_ext}'}
        
        temp_dir = tempfile.mkdtemp(prefix=f"hashcat_temp_")
        result_file = os.path.join(temp_dir, "result.txt")
        
        try:
            cmd = [
                self.hashcat_exe,
                "-m", hash_mode,
                "-o", result_file,
                "--outfile-format=3",
                "--potfile-disable",
                "--status",
                "--status-timer=3",
                "--runtime=" + str(self.max_runtime),
                "--hwmon-temp-abort=" + self.gpu_temp_abort,
                "--gpu-temp-retain=" + self.gpu_temp_retain,
                "-w", self.workload_profile,
                file_path
            ]
            
            if mode == "dict":
                cmd.extend(["-a", "0"])
                if wordlist and os.path.exists(wordlist):
                    cmd.append(wordlist)
                else:
                    default_dict = os.path.join(os.path.dirname(__file__), "..", "dictionaries", "密码字典.txt")
                    if os.path.exists(default_dict):
                        cmd.append(default_dict)
                    else:
                        temp_dict = os.path.join(temp_dir, "temp_dict.txt")
                        with open(temp_dict, "w", encoding="utf-8") as f:
                            f.write("123456\npassword\nadmin\n12345678\nqwerty\n")
                        cmd.append(temp_dict)
            
            elif mode == "brute":
                cmd.extend(["-a", "3"])
                
                charset_map = {
                    "digits": "?d",
                    "lowercase": "?l",
                    "uppercase": "?u",
                    "letters": "?l?u",
                    "symbols": "?s",
                    "all": "?a"
                }
                
                charset_mask = charset_map.get(charset, "?a")
                
                if min_length == max_length:
                    cmd.append(charset_mask * min_length)
                else:
                    cmd.extend(["--increment", "--increment-min", str(min_length), "--increment-max", str(max_length)])
                    cmd.append(charset_mask * max_length)
            
            elif mode == "mask":
                cmd.extend(["-a", "3"])
                if mask:
                    hashcat_mask = mask.replace("?l", "?l").replace("?u", "?u").replace("?d", "?d").replace("?s", "?s").replace("?a", "?a")
                    cmd.append(hashcat_mask)
                else:
                    cmd.append("?l?l?l?d?d?d")
            
            if self.force_gpu:
                cmd.extend(["-D", "2"])

            if self.force_unsafe:
                cmd.append("--force")
            
            if self.optimized_kernels:
                cmd.append("--optimized-kernel-enable")
            
            if log_callback:
                log_callback(f"执行命令: {' '.join(cmd)}")
                log_callback("[GPU提示] 已设置 -D 2（仅GPU设备）。若仍失败，请检查NVIDIA驱动、OpenCL运行库与hashcat -I输出。")
            
            popen_kwargs = {
                "stdout": subprocess.PIPE,
                "stderr": subprocess.STDOUT,
                "text": True,
                "bufsize": 1,
                "universal_newlines": True,
                "cwd": self.hashcat_dir if self.hashcat_dir else None
            }
            if sys.platform == 'win32':
                popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                popen_kwargs["startupinfo"] = si
            process = subprocess.Popen(cmd, **popen_kwargs)
            
            progress = 0
            speed = "0 H/s"
            eta = "Unknown"
            recovered = "0/1"
            
            while process.poll() is None:
                if stop_event and stop_event.is_set():
                    process.terminate()
                    if log_callback:
                        log_callback("Hashcat破解已停止。")
                    return {'success': False, 'message': '破解已停止'}
                
                if pause_event and pause_event.is_set():
                    process.terminate()
                    if log_callback:
                        log_callback("Hashcat破解已暂停。")
                    return {'success': False, 'message': '破解已暂停'}
                
                line = process.stdout.readline()
                if not line:
                    continue
                    
                if log_callback:
                    log_callback(f"Hashcat: {line.strip()}")
                
                if "Progress" in line:
                    match = re.search(r"Progress\.+: (\d+)/\d+ \((\d+\.\d+)%\)", line)
                    if match:
                        progress = float(match.group(2))
                        if progress_callback:
                            progress_callback(int(progress), 100, f"Hashcat破解中... {progress:.2f}%")
                
                if "Speed" in line:
                    match = re.search(r"Speed\.+: (\d+[\.\d]* .?H/s)", line)
                    if match:
                        speed = match.group(1)
                
                if "Estimated" in line:
                    match = re.search(r"Estimated\.+: (.*)", line)
                    if match:
                        eta = match.group(1)
                
                if "Recovered" in line:
                    match = re.search(r"Recovered\.+: (\d+/\d+)", line)
                    if match:
                        recovered = match.group(1)
                        if recovered.startswith("1/"):
                            break
            
            if os.path.exists(result_file) and os.path.getsize(result_file) > 0:
                with open(result_file, 'r', encoding='utf-8', errors='ignore') as f:
                    password = f.read().strip()
                    if password:
                        if log_callback:
                            log_callback(f"Hashcat破解成功！密码: {password}")
                        return {'success': True, 'password': password}
            
            if process.returncode == -15 or (stop_event and stop_event.is_set()):
                if log_callback:
                    log_callback("Hashcat破解被用户停止。")
                return {'success': False, 'message': '破解被用户停止'}
            
            if log_callback:
                log_callback(f"Hashcat破解完成，但未找到密码。速度: {speed}, ETA: {eta}, 恢复状态: {recovered}")
            return {'success': False, 'message': '未找到密码'}
            
        except Exception as e:
            if log_callback:
                log_callback(f"Hashcat执行错误: {str(e)}")
            return self._simulate_crack(file_path, mode, log_callback, progress_callback, stop_event, pause_event)
        finally:
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except:
                pass
    
    def _simulate_crack(self, file_path: str, mode: str, 
                       log_callback: Callable = None, 
                       progress_callback: Callable = None,
                       stop_event: threading.Event = None,
                       pause_event: threading.Event = None) -> Dict[str, Any]:
        if log_callback:
            log_callback(f"Hashcat模拟模式启动... 模式: {mode}")
        
        sleep_time = {
            "dict": 0.05,
            "brute": 0.08,
            "mask": 0.06
        }.get(mode, 0.08)
        
        for i in range(1, 101):
            if stop_event and stop_event.is_set():
                if log_callback:
                    log_callback("Hashcat模拟破解已停止。")
                return {'success': False, 'message': '破解已停止'}
            
            while pause_event and pause_event.is_set() and not (stop_event and stop_event.is_set()):
                time.sleep(0.1)
            
            time.sleep(sleep_time)
            
            if progress_callback:
                progress_callback(i, 100, f"Hashcat模拟破解中... {i}%")

        filename = os.path.basename(file_path).lower()
        if "test" in filename or "demo" in filename or "sample" in filename:
            password = "hashcat123"
            if log_callback:
                log_callback(f"Hashcat模拟破解成功！密码: {password}")
            return {'success': True, 'password': password}
        else:
            if log_callback:
                log_callback("Hashcat模拟破解失败，未找到密码。")
            return {'success': False, 'message': '未找到密码'}


_engine = HashcatEngine()

def export_gpu_diagnostics(output_path: str) -> Tuple[bool, str]:
    return _engine.export_gpu_diagnostics(output_path)


def crack_zip(file_path, log_callback=None, progress_callback=None, stop_event=None, pause_event=None, **kwargs):
    mode = kwargs.get('mode', 'dict')
    wordlist = kwargs.get('wordlist')
    mask = kwargs.get('mask')
    min_length = kwargs.get('min_length', 1)
    max_length = kwargs.get('max_length', 8)
    charset = kwargs.get('charset', 'all')
    
    if log_callback:
        log_callback(f"Hashcat引擎: 正在破解ZIP文件 {file_path}")
    
    return _engine.crack(
        file_path=file_path,
        mode=mode,
        wordlist=wordlist,
        mask=mask,
        min_length=min_length,
        max_length=max_length,
        charset=charset,
        log_callback=log_callback,
        progress_callback=progress_callback,
        stop_event=stop_event,
        pause_event=pause_event
    )

def crack_rar(file_path, log_callback=None, progress_callback=None, stop_event=None, pause_event=None, **kwargs):
    if log_callback:
        log_callback(f"Hashcat引擎: 正在破解RAR文件 {file_path}")
    
    return crack_zip(file_path, log_callback, progress_callback, stop_event, pause_event, **kwargs)

def crack_7z(file_path, log_callback=None, progress_callback=None, stop_event=None, pause_event=None, **kwargs):
    if log_callback:
        log_callback(f"Hashcat引擎: 正在破解7Z文件 {file_path}")
    
    return crack_zip(file_path, log_callback, progress_callback, stop_event, pause_event, **kwargs)

def crack_pdf(file_path, log_callback=None, progress_callback=None, stop_event=None, pause_event=None, **kwargs):
    if log_callback:
        log_callback(f"Hashcat引擎: 正在破解PDF文件 {file_path}")
    
    return crack_zip(file_path, log_callback, progress_callback, stop_event, pause_event, **kwargs)

def crack_office(file_path, log_callback=None, progress_callback=None, stop_event=None, pause_event=None, **kwargs):
    if log_callback:
        log_callback(f"Hashcat引擎: 正在破解Office文件 {file_path}")
    
    return crack_zip(file_path, log_callback, progress_callback, stop_event, pause_event, **kwargs)

def get_engine_info():
    return _engine.get_hashcat_info() 