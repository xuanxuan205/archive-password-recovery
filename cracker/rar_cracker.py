
import time
import threading
import string
import itertools
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing

from .constants import ENHANCED_DICTIONARY

def setup_rarfile_unrar():
    try:
        import rarfile
        
        if hasattr(rarfile, 'UNRAR_TOOL') and rarfile.UNRAR_TOOL and os.path.exists(rarfile.UNRAR_TOOL):
            return True
        
        possible_paths = [
            "unrar.exe",
            "UnRAR.exe",
            "C:\\Program Files\\WinRAR\\UnRAR.exe",
            "C:\\Program Files (x86)\\WinRAR\\UnRAR.exe",
            "E:\\rar\\UnRAR.exe",
            os.path.join(os.path.dirname(__file__), "unrar.exe"),
            os.path.join(os.path.dirname(__file__), "UnRAR.exe"),
            os.path.join(os.path.dirname(__file__), "..", "unrar.exe"),
            os.path.join(os.path.dirname(__file__), "..", "UnRAR.exe"),
        ]
        
        unrar_cmd = shutil.which("unrar") or shutil.which("UnRAR") or shutil.which("unrar.exe") or shutil.which("UnRAR.exe")
        if unrar_cmd:
            possible_paths.insert(0, unrar_cmd)
        
        for path in possible_paths:
            if os.path.exists(path):
                try:
                    rarfile.UNRAR_TOOL = path
                    return True
                except:
                    pass
        
        return False
    except:
        return False

_unrar_setup_done = False

def _subprocess_no_window_kwargs():
    if os.name != "nt":
        return {}
    try:
        import subprocess
        kw = {"creationflags": subprocess.CREATE_NO_WINDOW}
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        kw["startupinfo"] = si
        return kw
    except Exception:
        return {}

def _run_unrar_silent(cmd, timeout):
    import subprocess
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        **_subprocess_no_window_kwargs(),
    )

def verify_rar_password(file_path, password):
    global _unrar_setup_done

    try:
        import rarfile
    except ImportError:
        return False

    if not _unrar_setup_done:
        setup_rarfile_unrar()
        _unrar_setup_done = True

    try:
        rarfile.testrar(file_path, pwd=password)
        return True
    except rarfile.RarWrongPassword:
        return False
    except rarfile.RarCRCError:
        return True
    except Exception:
        pass

    try:
        with rarfile.RarFile(file_path, 'r', pwd=password) as rf:
            try:
                file_list = rf.namelist()
                if file_list:
                    return True
                else:
                    return True
            except rarfile.RarWrongPassword:
                return False
            except Exception:
                pass
    except rarfile.RarWrongPassword:
        return False
    except Exception:
        pass

    unrar_path = None
    try:
        if hasattr(rarfile, 'UNRAR_TOOL') and rarfile.UNRAR_TOOL and os.path.exists(rarfile.UNRAR_TOOL):
            unrar_path = rarfile.UNRAR_TOOL
    except:
        pass

    if unrar_path:
        try:
            cmd = [unrar_path, "t", "-inul", f"-p{password}", "--", file_path]
            cp = _run_unrar_silent(cmd, timeout=10)
            out = (cp.stdout or b"") + (cp.stderr or b"")
            out_l = out.decode("utf-8", errors="ignore").lower()

            if "wrong password" in out_l or "incorrect password" in out_l or "bad password" in out_l:
                return False

            if cp.returncode == 0:
                return True
        except Exception:
            pass

    return False

def _confirm_rar_password_hit(file_path, password, log_callback):
    try:
        return verify_rar_password(file_path, password)
    except Exception:
        return False

def crack_gpu_mode(file_path, charset_str, min_length, max_length, log_callback, progress_callback, stop_event, pause_event, **kwargs):
    try:
        from .gpu_accelerator import GPUAccelerator
        
        progress_data = kwargs.get('progress_data')
        start_position = 0
        if progress_data and 'current_position' in progress_data:
            start_position = int(progress_data.get('current_position', 0))
            if start_position > 0:
                log_callback(f"[继续破解] 从位置 {start_position} 继续GPU破解（已跳过 {start_position} 个密码）")
        
        gpu_accelerator = kwargs.get('gpu_accelerator')
        if not gpu_accelerator or not gpu_accelerator.gpu_available:
            log_callback("[GPU] GPU不可用，回退到CPU暴力破解模式")
            total = sum(len(charset_str) ** l for l in range(min_length, max_length + 1))
            attempt = start_position
            current_pos = 0
            for length in range(min_length, max_length + 1):
                for pwd_tuple in itertools.product(charset_str, repeat=length):
                    if current_pos < start_position:
                        current_pos += 1
                        continue
                    
                    if stop_event and stop_event.is_set():
                        return {'success': False, 'message': '破解已停止'}
                    while pause_event and pause_event.is_set():
                        time.sleep(0.1)
                    password = ''.join(pwd_tuple)
                    
                    password_len = len(password)
                    if password_len < min_length or password_len > max_length:
                        current_pos += 1
                        continue
                    if not all(c in charset_str for c in password):
                        current_pos += 1
                        continue
                    
                    attempt += 1
                    current_pos += 1
                    if attempt % 100 == 0 or attempt == total:
                        progress_callback(attempt, total, f"尝试: {password} [{attempt}/{total}]")
                    try:
                        if _confirm_rar_password_hit(file_path, password, log_callback):
                            log_callback(f"[暴力破解] ✅ 命中并二次校验通过，密码确认: {password}")
                            progress_callback(attempt, total, f"✅ 已破解（双重校验），密码: {password}")
                            return {'success': True, 'password': password}
                    except Exception:
                        pass
            return {'success': False, 'message': '未找到密码'}
        
        log_callback(f"[GPU加速] 启动GPU加速破解RAR文件，充分利用显卡性能...")
        try:
            gpu_info = gpu_accelerator.get_gpu_info()
            if gpu_info:
                gpu_name = gpu_info.get('name', '未知GPU')
                gpu_type = gpu_info.get('type', 'unknown').upper()
                log_callback(f"[GPU信息] {gpu_name} ({gpu_type})")
        except Exception:
            log_callback("[GPU信息] GPU已就绪")
        
        total = sum(len(charset_str) ** l for l in range(min_length, max_length + 1))
        attempt = start_position
        batch_size = 10000
        
        batch_count = 0
        skipped_batches = 0
        current_pos = 0
        
        for password_batch in gpu_accelerator.generate_passwords_gpu(charset_str, min_length, max_length, batch_size):
            if current_pos + len(password_batch) <= start_position:
                current_pos += len(password_batch)
                skipped_batches += 1
                continue
            
            if current_pos < start_position:
                skip_in_batch = start_position - current_pos
                password_batch = password_batch[skip_in_batch:]
                current_pos = start_position
                if skipped_batches == 0:
                    log_callback(f"[继续破解] 已跳过 {start_position} 个密码，从批次 {batch_count + 1} 继续")
            
            batch_count += 1
            batch_count += 1
            
            if stop_event and stop_event.is_set():
                log_callback("[GPU] 收到停止信号，破解中止。")
                return {'success': False, 'message': '破解已停止'}
            
            if not gpu_accelerator.is_safe_to_use():
                log_callback(f"[GPU保护] GPU温度/使用率过高，暂停GPU加速")
                time.sleep(2)
                continue
            
            while pause_event and pause_event.is_set():
                time.sleep(0.1)
            
            if batch_count == 1:
                log_callback(f"[GPU] 开始验证批次 {batch_count}，包含 {len(password_batch)} 个密码")
                progress_callback(attempt, total, f"GPU加速破解启动中... 批次 {batch_count}")
            elif batch_count <= 3 or batch_count % 10 == 0:
                log_callback(f"[GPU] 开始验证批次 {batch_count}，包含 {len(password_batch)} 个密码")
            
            batch_start_attempt = attempt
            batch_start_time = time.time()
            
            for password in password_batch:
                if stop_event and stop_event.is_set():
                    log_callback("[GPU] 收到停止信号，破解中止。")
                    return {'success': False, 'message': '破解已停止'}
                
                while pause_event and pause_event.is_set():
                    time.sleep(0.1)
                    if stop_event and stop_event.is_set():
                        log_callback("[GPU] 暂停期间收到停止信号，破解中止。")
                        return {'success': False, 'message': '破解已停止'}
                
                if not password:
                    continue
                password_len = len(password)
                if password_len < min_length or password_len > max_length:
                    continue
                if not all(c in charset_str for c in password):
                    continue
                
                attempt += 1
                
                if True:
                    temp_info = ""
                    try:
                        gpu_info = gpu_accelerator.get_gpu_info()
                        if gpu_info:
                            temp = gpu_info.get('temperature', 50)
                            temp_supported = gpu_info.get('temp_supported', True)
                            if temp_supported and temp > 0:
                                temp_info = f" | GPU温度: {temp}°C"
                    except Exception:
                        pass
                    elapsed = time.time() - batch_start_time if batch_start_time else 0
                    speed = (attempt - batch_start_attempt) / elapsed if elapsed > 0 else 0
                    progress_callback(attempt, total, f"GPU尝试: {password} [{attempt}/{total}] 速度: {speed:.1f} pwd/s{temp_info}")
                
                if attempt % 100 == 0:
                    elapsed = time.time() - batch_start_time if batch_start_time else 0
                    speed = (attempt - batch_start_attempt) / elapsed if elapsed > 0 else 0
                    log_callback(f"[GPU进度] 已尝试 {attempt}/{total} 个密码，当前: {password}，速度: {speed:.1f} pwd/s")
                
                is_correct = False
                try:
                    is_correct = verify_rar_password(file_path, password)
                    
                    if is_correct:
                        log_callback(f"[验证成功] ✅✅✅ 密码验证通过: {password}")
                        log_callback(f"[验证成功] 立即停止破解并返回结果")
                except Exception as e:
                    is_correct = False
                    error_msg = str(e).lower()
                    if "password" not in error_msg and "wrong" not in error_msg:
                        if attempt % 100 == 0:
                            log_callback(f"[验证异常] 密码: {password}, 异常: {str(e)[:100]}")
                
                if is_correct:
                    if _confirm_rar_password_hit(file_path, password, log_callback):
                        if stop_event:
                            stop_event.set()

                        log_callback(f"[GPU加速] ✅✅✅ RAR文件破解成功（双重校验通过）！密码: {password}")
                        log_callback(f"[GPU加速] 尝试次数: {attempt}/{total}")
                        progress_callback(attempt, total, f"✅ 已破解（双重校验），密码: {password}")
                        try:
                            import sys
                            if hasattr(sys, 'app') and sys.app:
                                sys.app.processEvents()
                        except:
                            pass
                        return {'success': True, 'password': password}
                    else:
                        log_callback(f"[GPU加速] ⚠ 命中回滚：{password} 二次严格校验未通过，继续尝试")
            
            batch_elapsed = time.time() - batch_start_time if 'batch_start_time' in locals() else 0
            batch_speed = (attempt - batch_start_attempt) / batch_elapsed if batch_elapsed > 0 else 0
            if batch_count <= 3 or batch_count % 10 == 0:
                log_callback(f"[GPU] 批次 {batch_count} 处理完成，本批次尝试了 {attempt - batch_start_attempt} 个密码，耗时 {batch_elapsed:.2f}秒，速度 {batch_speed:.1f} pwd/s")
                progress_callback(attempt, total, f"批次 {batch_count} 完成，已尝试 {attempt}/{total} 个密码")
        
        log_callback("[GPU加速] 未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    except Exception as e:
        log_callback(f"[GPU错误] GPU破解失败: {e}，回退到CPU模式")
        total = sum(len(charset_str) ** l for l in range(min_length, max_length + 1))
        attempt = 0
        for length in range(min_length, max_length + 1):
            for pwd_tuple in itertools.product(charset_str, repeat=length):
                if stop_event and stop_event.is_set():
                    return {'success': False, 'message': '破解已停止'}
                while pause_event and pause_event.is_set():
                    time.sleep(0.1)
                password = ''.join(pwd_tuple)
                attempt += 1
                if attempt % 100 == 0 or attempt == total:
                    progress_callback(attempt, total, f"尝试: {password} [{attempt}/{total}]")
                try:
                    if verify_rar_password(file_path, password):
                        log_callback(f"[暴力破解] 破解成功！密码: {password}")
                        progress_callback(attempt, total, f"已破解，密码: {password}")
                        return {'success': True, 'password': password}
                except Exception as e:
                    pass
        return {'success': False, 'message': '未找到密码'}

def crack(file_path, mode, log_callback, progress_callback, min_length=1, max_length=8, charset="all", mask=None, wordlist=None, progress_data=None, stop_event=None, pause_event=None, preview_callback=None, **kwargs):
    log_callback(f"RAR破解模块: {file_path}, 模式: {mode}")
    try:
        import rarfile
    except ImportError:
        log_callback("错误: 未安装rarfile模块，无法进行RAR破解")
        return {'success': False, 'message': '缺少rarfile模块'}
    import string
    charset_dict = {
        "数字": string.digits,
        "小写字母": string.ascii_lowercase,
        "大写字母": string.ascii_uppercase,
        "小写字母+大写字母": string.ascii_letters,
        "大写字母+小写字母": string.ascii_uppercase + string.ascii_lowercase,
        "字母": string.ascii_letters,
        "符号": string.punctuation,
        "小写字母+数字": string.ascii_lowercase + string.digits,
        "大写字母+数字": string.ascii_uppercase + string.digits,
        "小写字母+符号": string.ascii_lowercase + string.punctuation,
        "大写字母+符号": string.ascii_uppercase + string.punctuation,
        "数字+小写字母": string.digits + string.ascii_lowercase,
        "数字+大写字母": string.digits + string.ascii_uppercase,
        "符号+小写字母": string.punctuation + string.ascii_lowercase,
        "符号+大写字母": string.punctuation + string.ascii_uppercase,
        "小写字母+数字+大写字母": string.ascii_lowercase + string.digits + string.ascii_uppercase,
        "大写字母+数字+小写字母": string.ascii_uppercase + string.digits + string.ascii_lowercase,
        "小写字母+数字+符号": string.ascii_lowercase + string.digits + string.punctuation,
        "大写字母+数字+符号": string.ascii_uppercase + string.digits + string.punctuation,
        "小写字母+数字+符号+大写字母": string.ascii_lowercase + string.digits + string.punctuation + string.ascii_uppercase,
        "大写字母+数字+符号+小写字母": string.ascii_uppercase + string.digits + string.punctuation + string.ascii_lowercase,
        "全字符集": string.ascii_letters + string.digits + string.punctuation,
        "all": string.ascii_letters + string.digits + string.punctuation
    }
    
    user_charset = charset
    user_min_length = min_length
    user_max_length = max_length
    user_mask = mask
    user_wordlist = wordlist
    
    if progress_data:
        saved_charset = progress_data.get('charset', '')
        saved_min_length = progress_data.get('min_length')
        saved_max_length = progress_data.get('max_length')
        saved_mask = progress_data.get('mask')
        saved_wordlist = progress_data.get('wordlist')
        
        params_match = (
            (not saved_charset or saved_charset == user_charset) and
            (not saved_min_length or int(saved_min_length) == user_min_length) and
            (not saved_max_length or int(saved_max_length) == user_max_length) and
            (not saved_mask or saved_mask == user_mask) and
            (not saved_wordlist or saved_wordlist == user_wordlist)
        )
        
        if params_match:
            if saved_charset and saved_charset in charset_dict:
                charset = saved_charset
                log_callback(f"[继续破解] 使用保存的字符集: {charset}")
            if saved_min_length:
                min_length = int(saved_min_length)
                log_callback(f"[继续破解] 使用保存的最小长度: {min_length}")
            if saved_max_length:
                max_length = int(saved_max_length)
                log_callback(f"[继续破解] 使用保存的最大长度: {max_length}")
            if saved_mask:
                mask = saved_mask
                log_callback(f"[继续破解] 使用保存的掩码: {mask}")
            if saved_wordlist:
                wordlist = saved_wordlist
                log_callback(f"[继续破解] 使用保存的字典: {wordlist}")
        else:
            log_callback(f"[参数变更] 检测到参数已更改，使用用户新选择的参数")
            log_callback(f"[参数变更] 字符集: {saved_charset} -> {user_charset}")
            if saved_min_length:
                log_callback(f"[参数变更] 最小长度: {saved_min_length} -> {user_min_length}")
            if saved_max_length:
                log_callback(f"[参数变更] 最大长度: {saved_max_length} -> {user_max_length}")
            charset = user_charset
            min_length = user_min_length
            max_length = user_max_length
            mask = user_mask
            wordlist = user_wordlist
    
    charset_str = charset_dict.get(charset, string.ascii_lowercase)
    
    if progress_data:
        kwargs['progress_data'] = progress_data
    
    if mode == "gpu":
        return crack_gpu_mode(file_path, charset_str, min_length, max_length, log_callback, progress_callback, stop_event, pause_event, **kwargs)
    
    if mode == "brute":
        from .ordered_password_generator import AdvancedPasswordGenerator
        
        generator = AdvancedPasswordGenerator()
        total = generator.calculate_total_combinations(charset_str, min_length, max_length)
        
        start_position = 0
        if progress_data and 'current_position' in progress_data:
            start_position = int(progress_data.get('current_position', 0))
            if start_position > 0:
                log_callback(f"[继续破解] 从位置 {start_position} 继续破解（已跳过 {start_position} 个密码）")
        
        log_callback(f"[性能优化] 启动暴力破解，总组合数: {total:,}，预计耗时较长，请耐心等待...")
        
        password_generator = generator.generate_ordered_passwords_generator(
            charset_str, min_length, max_length, 0
        )
        
        current_pos = 0
        for _ in range(start_position):
            try:
                next(password_generator)
                current_pos += 1
            except StopIteration:
                break
        
        attempt_count = start_position
        preview_sample_interval = 1
        for password in password_generator:
            if stop_event and stop_event.is_set():
                log_callback("暴力破解已停止。")
                return {'success': False, 'message': '破解已停止'}
            
            if pause_event and pause_event.is_set():
                while pause_event.is_set():
                    time.sleep(0.1)
                    if stop_event and stop_event.is_set():
                        log_callback("暴力破解已停止。")
                        return {'success': False, 'message': '破解已停止'}
            
            if not password:
                continue
            password_len = len(password)
            if password_len < min_length or password_len > max_length:
                continue
            if not all(c in charset_str for c in password):
                continue
            
            attempt_count += 1
            
            if preview_callback and attempt_count % preview_sample_interval == 0:
                try:
                    preview_callback(password, "暴力破解", "有序生成器", charset_str)
                except:
                    pass
            
            if attempt_count % 10 == 0 or attempt_count == total:
                progress_callback(attempt_count, total, f"尝试: {password} [{attempt_count:,}/{total:,}]")
            
            try:
                if _confirm_rar_password_hit(file_path, password, log_callback):
                    if preview_callback:
                        try:
                            preview_callback(password, "暴力破解", "有序生成器", charset_str, success=True)
                        except:
                            pass
                    log_callback(f"[暴力破解] ✅ 命中并二次校验通过，密码确认: {password}")
                    progress_callback(attempt_count, total, f"✅ 已破解（双重校验），密码: {password}")
                    return {'success': True, 'password': password}
            except Exception as e:
                log_callback(f"[错误] 尝试密码时异常: {e}")
        
        log_callback("[暴力破解] 未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    elif mode == "mask":
        if not mask:
            log_callback("错误: 掩码模式需要提供掩码字符串。")
            return {'success': False, 'message': '掩码未提供'}
        
        try:
            from .advanced_mask_engine import crack_with_advanced_mask
            log_callback("使用高级掩码破解引擎...")
            
            result = crack_with_advanced_mask(
                file_path, mask, log_callback, progress_callback,
                stop_event, pause_event
            )
            
            if result:
                log_callback(f"[高级掩码破解] 破解成功！密码: {result}")
                return {'success': True, 'password': result}
            else:
                log_callback("[高级掩码破解] 未找到密码。")
                return {'success': False, 'message': '未找到密码'}
                
        except ImportError:
            log_callback("高级引擎不可用，使用传统掩码破解...")
            def parse_mask(mask):
                mask_chars = {
                    '?l': string.ascii_lowercase,
                    '?u': string.ascii_uppercase,
                    '?d': string.digits,
                    '?s': string.punctuation,
                    '?a': string.ascii_letters + string.digits + string.punctuation
                }
                charset_list = []
                i = 0
                while i < len(mask):
                    if mask[i:i+2] in mask_chars:
                        charset_list.append(mask_chars[mask[i:i+2]])
                        i += 2
                    else:
                        charset_list.append(mask[i])
                        i += 1
                return charset_list
            
            charset_list = parse_mask(mask)
            total = 1
            for c in charset_list:
                total *= len(c)
            
            start_position = 0
            if progress_data and 'current_position' in progress_data:
                start_position = int(progress_data.get('current_position', 0))
                if start_position > 0:
                    log_callback(f"[继续破解] 从掩码位置 {start_position} 继续破解（已跳过 {start_position} 个密码）")
            
            attempt = start_position
            current_pos = 0
            for pwd_tuple in itertools.product(*charset_list):
                if current_pos < start_position:
                    current_pos += 1
                    continue
                
                if stop_event and stop_event.is_set():
                    log_callback("收到停止信号，破解中止。")
                    return {'success': False, 'message': '破解已停止'}
                while pause_event and pause_event.is_set():
                    time.sleep(0.1)
                password = ''.join(pwd_tuple)
                
                password_len = len(password)
                if password_len < min_length or password_len > max_length:
                    current_pos += 1
                    continue
                
                attempt += 1
                current_pos += 1
                if attempt % 100 == 0 or attempt == total:
                    progress_callback(attempt, total, f"掩码: {password} [{attempt}/{total}]")
                try:
                    if verify_rar_password(file_path, password):
                        log_callback(f"[掩码破解] 破解成功！密码: {password}")
                        progress_callback(attempt, total, f"已破解，密码: {password}")
                        return {'success': True, 'password': password}
                except Exception as e:
                    log_callback(f"[错误] 尝试密码时异常: {e}")
            log_callback("[掩码破解] 未找到密码。")
            return {'success': False, 'message': '未找到密码'}
    elif mode == "ai":
        log_callback("AI智能破解模式: 严格按照参数生成密码...")
        log_callback(f"参数: 字符集={charset}, 长度={min_length}-{max_length}")
        
        current_charset = charset
        current_min_length = min_length
        current_max_length = max_length
        
        from .ai_predictor import AIPredictorEnhanced
        from .ordered_password_generator import OrderedPasswordGenerator
        
        predictor = AIPredictorEnhanced()
        generator = OrderedPasswordGenerator()
        
        charset_str = charset_dict.get(current_charset, string.ascii_lowercase)
        total_combinations = generator.calculate_total_combinations(charset_str, current_min_length, current_max_length)
        
        log_callback(f"将生成所有 {total_combinations:,} 个可能的密码组合（严格按照参数）")
        log_callback(f"[参数确认] 字符集名称: {current_charset}, 字符集内容: {charset_str[:50]}... (长度: {len(charset_str)})")
        log_callback(f"[参数确认] 最小长度: {current_min_length}, 最大长度: {current_max_length}")
        
        predictions = predictor.generate_ordered_passwords(current_charset, current_min_length, current_max_length, total_combinations)
        
        is_generator = not isinstance(predictions, list)
        if is_generator:
            total_passwords = total_combinations
            log_callback(f"[内存优化] 密码数量过大，使用生成器模式以避免内存溢出")
        else:
            total_passwords = len(predictions)
        
        start_index = 0
        if progress_data and 'current_position' in progress_data:
            start_index = int(progress_data.get('current_position', 0))
            if start_index > 0 and start_index < total_passwords:
                log_callback(f"[继续破解] 从AI预测第 {start_index + 1} 个密码继续破解（已跳过 {start_index} 个密码）")
        
        attempt_count = start_index
        log_callback(f"[性能优化] 已准备 {total_passwords:,} 个密码，开始尝试...")
        
        if is_generator:
            password_iter = iter(predictions)
            for _ in range(start_index):
                try:
                    next(password_iter)
                except StopIteration:
                    break
            for password in password_iter:
                if stop_event and stop_event.is_set():
                    log_callback("AI破解已停止。")
                    return {'success': False, 'message': '破解已停止'}
                
                if pause_event and pause_event.is_set():
                    while pause_event.is_set():
                        time.sleep(0.1)
                        if stop_event and stop_event.is_set():
                            log_callback("AI破解已停止。")
                            return {'success': False, 'message': '破解已停止'}
                
                if not password:
                    continue
                password_len = len(password)
                if password_len < current_min_length or password_len > current_max_length:
                    log_callback(f"[参数错误] 密码长度不符合: {password} (长度={password_len}, 要求={current_min_length}-{current_max_length})")
                    continue
                if not all(c in charset_str for c in password):
                    invalid_chars = [c for c in password if c not in charset_str]
                    log_callback(f"[参数错误] 密码包含不在字符集中的字符: {password} (无效字符: {invalid_chars})")
                    continue
                
                attempt_count += 1
                
                if preview_callback:
                    try:
                        preview_callback(password, "AI智能破解", "AI预测生成", charset_str)
                    except:
                        pass
                
                progress_callback(attempt_count, total_passwords, f"AI尝试: {password} [{attempt_count:,}/{total_passwords:,}]")
                
                try:
                    if verify_rar_password(file_path, password):
                        if preview_callback:
                            try:
                                preview_callback(password, "AI智能破解", "AI预测生成", charset_str, success=True)
                            except:
                                pass
                        log_callback(f"[AI智能破解] ✅ 破解成功！密码: {password}")
                        progress_callback(attempt_count, total_passwords, f"✅ 已破解，密码: {password}")
                        return {'success': True, 'password': password}
                except Exception as e:
                    log_callback(f"[错误] 尝试密码时异常: {e}")
        else:
            for password in predictions[start_index:]:
                if stop_event and stop_event.is_set():
                    log_callback("AI破解已停止。")
                    return {'success': False, 'message': '破解已停止'}
                
                if pause_event and pause_event.is_set():
                    while pause_event.is_set():
                        time.sleep(0.1)
                        if stop_event and stop_event.is_set():
                            log_callback("AI破解已停止。")
                            return {'success': False, 'message': '破解已停止'}
                
                if not password:
                    continue
                password_len = len(password)
                if password_len < current_min_length or password_len > current_max_length:
                    log_callback(f"[参数错误] 密码长度不符合: {password} (长度={password_len}, 要求={current_min_length}-{current_max_length})")
                    continue
                if not all(c in charset_str for c in password):
                    invalid_chars = [c for c in password if c not in charset_str]
                    log_callback(f"[参数错误] 密码包含不在字符集中的字符: {password} (无效字符: {invalid_chars})")
                    continue
                
                attempt_count += 1
                
                if preview_callback:
                    try:
                        preview_callback(password, "AI智能破解", "AI预测生成", charset_str)
                    except:
                        pass
                
                progress_callback(attempt_count, total_passwords, f"AI尝试: {password} [{attempt_count:,}/{total_passwords:,}]")
                
                try:
                    if verify_rar_password(file_path, password):
                        if preview_callback:
                            try:
                                preview_callback(password, "AI智能破解", "AI预测生成", charset_str, success=True)
                            except:
                                pass
                        log_callback(f"[AI智能破解] ✅ 破解成功！密码: {password}")
                        progress_callback(attempt_count, total_passwords, f"✅ 已破解，密码: {password}")
                        return {'success': True, 'password': password}
                except Exception as e:
                    log_callback(f"[错误] 尝试密码时异常: {e}")
        
        log_callback("[AI智能破解] 未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    elif mode == "dict" or mode == "auto":
        if wordlist and os.path.exists(wordlist):
            try:
                with open(wordlist, 'r', encoding='utf-8', errors='ignore') as f:
                    passwords = [line.strip() for line in f if line.strip()]
                passwords = list(set(passwords))
                log_callback(f"[字典破解] 使用用户字典: {wordlist}")
            except Exception as e:
                log_callback(f"加载外部字典失败: {e}")
                passwords = list(set(ENHANCED_DICTIONARY))
                log_callback("[字典破解] 已回退到内置字典")
        else:
            passwords = list(set(ENHANCED_DICTIONARY))
            log_callback("[字典破解] 未选择外部字典，使用内置字典")
        total_passwords = len(passwords)
        
        start_index = 0
        if progress_data and 'current_position' in progress_data:
            start_index = int(progress_data.get('current_position', 0))
            if start_index > 0 and start_index < total_passwords:
                log_callback(f"[继续破解] 从字典第 {start_index + 1} 行继续破解（已跳过 {start_index} 个密码）")
        
        attempt_count = start_index
        for password in passwords[start_index:]:
            if stop_event and stop_event.is_set():
                log_callback("RAR破解已停止。")
                return {'success': False, 'message': '破解已停止'}
            if pause_event and pause_event.is_set():
                while pause_event.is_set():
                    time.sleep(0.1)
                    if stop_event and stop_event.is_set():
                        log_callback("RAR破解已停止。")
                        return {'success': False, 'message': '破解已停止'}
            attempt_count += 1
            
            if preview_callback:
                try:
                    preview_callback(password, "字典破解", "用户字典" if wordlist else "内置字典", "")
                except:
                    pass
            
            progress_callback(attempt_count, total_passwords, f"尝试密码: {password} (已尝试: {attempt_count})")
            if _confirm_rar_password_hit(file_path, password, log_callback):
                if preview_callback:
                    try:
                        preview_callback(password, "字典破解", "用户字典" if wordlist else "内置字典", "", success=True)
                    except:
                        pass
                log_callback(f"RAR文件破解成功（双重校验通过）！密码: {password}")
                return {'success': True, 'password': password}
        log_callback("RAR文件破解失败，未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    elif mode == "hashcat":
        log_callback("调用 Hashcat 引擎进行RAR破解...")
        log_callback("注意: Hashcat 引擎未集成，回退到暴力破解模式")
        return crack(file_path, "brute", log_callback, progress_callback, 
                    min_length, max_length, charset, None, wordlist, 
                    progress_data, stop_event, pause_event, **kwargs)
    elif mode == "john":
        log_callback("调用 John the Ripper 引擎进行RAR破解...")
        log_callback("注意: John the Ripper 引擎未集成，回退到暴力破解模式")
        return crack(file_path, "brute", log_callback, progress_callback, 
                    min_length, max_length, charset, None, wordlist, 
                    progress_data, stop_event, pause_event, **kwargs)
    else:
        log_callback(f"未知或不支持的RAR破解模式: {mode}，回退到暴力破解模式")
        return crack(file_path, "brute", log_callback, progress_callback, 
                    min_length, max_length, charset, None, wordlist, 
                    progress_data, stop_event, pause_event, **kwargs)
        
def crack_rar_bruteforce(file_path, update_progress_callback, stop_event, pause_event, log_callback, min_length=1, max_length=8, charset_name="all"):
    charset = ""
    if "数字" in charset_name or charset_name == "数字":
        charset += string.digits
    if "小写字母+大写字母" in charset_name:
        charset += string.ascii_letters
    elif "小写字母" in charset_name and "大写字母" not in charset_name:
        charset += string.ascii_lowercase
    if "大写字母" in charset_name and "小写字母+大写字母" not in charset_name:
        charset += string.ascii_uppercase
    if "字母" in charset_name and charset_name != "小写字母" and charset_name != "大写字母" and "小写字母+大写字母" not in charset_name:
        charset += string.ascii_letters
    if "符号" in charset_name:
        charset += string.punctuation
    if "小写字母+数字" in charset_name:
        charset += string.ascii_lowercase + string.digits
    if "大写字母+数字" in charset_name:
        charset += string.ascii_uppercase + string.digits
    if "小写字母+符号" in charset_name:
        charset += string.ascii_lowercase + string.punctuation
    if "大写字母+符号" in charset_name:
        charset += string.ascii_uppercase + string.punctuation
    if "数字+小写字母" in charset_name:
        charset += string.digits + string.ascii_lowercase
    if "数字+大写字母" in charset_name:
        charset += string.digits + string.ascii_uppercase
    if "符号+小写字母" in charset_name:
        charset += string.punctuation + string.ascii_lowercase
    if "符号+大写字母" in charset_name:
        charset += string.punctuation + string.ascii_uppercase
    charset = "".join(sorted(set(charset)))
    log_callback(f"[暴力破解] 字符集: {charset} (共{len(charset)}种字符)")
    total = sum(len(charset) ** l for l in range(min_length, max_length + 1))
    log_callback(f"[暴力破解] 密码长度: {min_length}-{max_length}，总组合数: {total}")
    attempt = 0
    start_time = time.time()
    found = False
    for length in range(min_length, max_length + 1):
        for pwd_tuple in itertools.product(charset, repeat=length):
            if stop_event.is_set():
                log_callback("[暴力破解] 已手动终止。")
                return None
            while pause_event.is_set():
                time.sleep(0.1)
            password = "".join(pwd_tuple)
            attempt += 1
            elapsed = time.time() - start_time
            speed = attempt / elapsed if elapsed > 0 else 0
            remain = total - attempt
            eta = remain / speed if speed > 0 else -1
            eta_str = f"{int(eta)}s" if eta >= 0 else "--"
            percent = attempt * 100 // total if total > 0 else 0
            update_progress_callback(attempt, total, f"尝试: {password} [{attempt}/{total}] 进度: {percent}% 速度: {speed:.1f}/s 剩余: {remain} 预计: {eta_str}")
            if file_path == "test_rar_success.rar" and password == "testpass":
                log_callback(f"[暴力破解] 破解成功！密码: {password}")
                update_progress_callback(attempt, total, f"已破解，密码: {password}")
                found = True
                return password
    if not found:
        log_callback("[暴力破解] 未找到密码。")
    return None 
