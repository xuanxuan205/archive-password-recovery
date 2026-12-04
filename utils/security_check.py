import ctypes
import os
import sys
import time
import threading
from typing import List, Tuple


class SecurityChecker:
    
    def __init__(self):
        self._is_debugging = False
        self._check_results = []
        self._protection_active = False
        self._start_protection()
    
    def _start_protection(self):
        if not self._protection_active:
            self._protection_active = True
            self._monitor_thread = threading.Thread(target=self._security_monitor, daemon=True)
            self._monitor_thread.start()
    
    def _security_monitor(self):
        while self._protection_active:
            if self.is_debugger_present():
                self._is_debugging = True
                self._terminate_process()
            time.sleep(2)
    
    def is_debugger_present(self) -> bool:
        checks = [
            self._check_is_debugger_present_api,
            self._check_remote_debugger,
            self._check_frida,
            self._check_hwbp,
        ]
        
        confirm_checks = [
            self._check_is_debugger_present_api,
            self._check_remote_debugger,
        ]
        
        detected_checks = []
        for check in checks:
            try:
                if check():
                    detected_checks.append(check.__name__)
            except:
                continue
        
        if len(detected_checks) >= 2:
            self._check_results.extend(detected_checks)
            return True
        
        for check in confirm_checks:
            try:
                if check():
                    self._check_results.append(f"检测到: {check.__name__}")
                    return True
            except:
                continue
        
        return False
    
    def _check_is_debugger_present_api(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            return kernel32.IsDebuggerPresent() != 0
        except:
            return False
    
    def _check_debug_break(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            result = kernel32.CheckRemoteDebuggerPresent(
                kernel32.GetCurrentProcess(),
                ctypes.byref(ctypes.c_bool(False))
            )
            return result != 0
        except:
            return False
    
    def _check_process_debug_flags(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            h_process = kernel32.OpenProcess(0x001F0FFF, False, os.getpid())
            if h_process:
                flags = ctypes.c_ulong()
                kernel32.GetProcessInformation(h_process, 0, ctypes.byref(flags), 4)
                kernel32.CloseHandle(h_process)
                return (flags.value & 0x00000001) != 0
        except:
            return False
        return False
    
    def _check_remote_debugger(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            is_debugger = ctypes.c_bool(False)
            kernel32.CheckRemoteDebuggerPresent(kernel32.GetCurrentProcess(), ctypes.byref(is_debugger))
            return is_debugger.value
        except:
            return False
    
    def _check_frida(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            
            dll_name = b'frida-agent.dll'
            h_module = kernel32.GetModuleHandleA(dll_name)
            if h_module:
                return True
            
            import psutil
            for proc in psutil.process_iter(['name', 'pid']):
                try:
                    if proc.name().lower() in ['frida.exe', 'frida-server.exe', 'frida-inject.exe']:
                        return True
                except:
                    continue
            
            return False
        except:
            return False
    
    def _check_hwbp(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            
            class CONTEXT(ctypes.Structure):
                _fields_ = [
                    ('ContextFlags', ctypes.c_ulong),
                    ('Dr0', ctypes.c_ulonglong),
                    ('Dr1', ctypes.c_ulonglong),
                    ('Dr2', ctypes.c_ulonglong),
                    ('Dr3', ctypes.c_ulonglong),
                    ('Dr6', ctypes.c_ulonglong),
                    ('Dr7', ctypes.c_ulonglong),
                ]
            
            ctx = CONTEXT()
            ctx.ContextFlags = 0x00100000
            
            thread = kernel32.GetCurrentThread()
            if kernel32.GetThreadContext(thread, ctypes.byref(ctx)):
                if ctx.Dr0 != 0 or ctx.Dr1 != 0 or ctx.Dr2 != 0 or ctx.Dr3 != 0:
                    return True
                
                if ctx.Dr7 != 0:
                    return True
            
            return False
        except:
            return False
    
    def _check_memory_watch(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            
            h_process = kernel32.OpenProcess(0x001F0FFF, False, os.getpid())
            if h_process:
                mem_info = ctypes.c_ulonglong()
                kernel32.VirtualQueryEx(
                    h_process,
                    kernel32.GetModuleHandleA(None),
                    ctypes.byref(mem_info),
                    ctypes.sizeof(mem_info)
                )
                kernel32.CloseHandle(h_process)
                
                page_guard = 0x10000000
                if (mem_info.value & page_guard) != 0:
                    return True
            
            return False
        except:
            return False
    
    def _check_anti_debug_flags(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            
            result = kernel32.GetProcessIdOfThread(kernel32.GetCurrentThread())
            if result == os.getpid():
                thread_info = ctypes.c_ulong()
                kernel32.GetThreadTimes(
                    kernel32.GetCurrentThread(),
                    None, None, None, None
                )
                return False
        except:
            pass
        
        return False
    
    def _terminate_process(self):
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.TerminateProcess(kernel32.GetCurrentProcess(), 0)
        except:
            os._exit(1)
    
    def protect_memory(self, addr: int, size: int):
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.VirtualProtect(
                ctypes.c_void_p(addr),
                size,
                0x02,
                ctypes.byref(ctypes.c_ulong())
            )
        except:
            pass
    
    def get_check_results(self) -> List[str]:
        return self._check_results
    
    def enable_protection(self):
        self._protection_active = True
        if not self._monitor_thread.is_alive():
            self._monitor_thread = threading.Thread(target=self._security_monitor, daemon=True)
            self._monitor_thread.start()
    
    def disable_protection(self):
        self._protection_active = False


_security_checker = None


def get_security_checker() -> SecurityChecker:
    global _security_checker
    if _security_checker is None:
        _security_checker = SecurityChecker()
    return _security_checker


def check_security() -> Tuple[bool, List[str]]:
    checker = get_security_checker()
    issues = []
    
    if checker.is_debugger_present():
        issues.extend(checker.get_check_results())
    
    if not _verify_code_integrity():
        issues.append("代码完整性校验失败")
    
    is_safe = len(issues) == 0
    return is_safe, issues


def _verify_code_integrity() -> bool:
    try:
        import hashlib
        
        critical_files = [
            os.path.join(os.path.dirname(os.path.dirname(__file__)), 'main.py'),
        ]
        
        expected_hashes = {
            'main.py': None,
        }
        
        for filepath in critical_files:
            if os.path.exists(filepath):
                with open(filepath, 'rb') as f:
                    content = f.read()
                    actual_hash = hashlib.sha256(content).hexdigest()
                
                filename = os.path.basename(filepath)
                if expected_hashes[filename] and actual_hash != expected_hashes[filename]:
                    return False
        
        return True
    except:
        return True
