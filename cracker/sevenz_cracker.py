
import time
import threading
import string
import itertools
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing

from .constants import CHARSET_DICT

def crack(file_path, mode, log_callback, progress_callback, min_length=1, max_length=8, charset="all", mask=None, wordlist=None, progress_data=None, stop_event=None, pause_event=None, preview_callback=None, **kwargs):
    volume_mode = bool(kwargs.get('volume_mode', False))
    volume_files = kwargs.get('volume_files') or []
    volume_entry_file = kwargs.get('volume_entry_file')
    if volume_mode and volume_entry_file:
        file_path = volume_entry_file
        log_callback(f"7Z破解模块(分卷模式): 入口卷={file_path}, 分卷数={len(volume_files)}, 模式={mode}")
    else:
        log_callback(f"7Z破解模块: {file_path}, 模式: {mode}")
    try:
        import py7zr
    except ImportError:
        log_callback("错误: 未安装py7zr模块，无法进行7Z破解")
        return {'success': False, 'message': '缺少py7zr模块'}
    
    charset_str = CHARSET_DICT.get(charset, string.ascii_lowercase)
    
    def verify_7z_password(file_path, password):
        import tempfile
        import shutil
        temp_dir = None

        try:
            with py7zr.SevenZipFile(file_path, mode='r', password=password) as archive:
                names = archive.getnames()
                file_names = [n for n in names if not n.endswith('/')]
                if not file_names:
                    return False

                test_name = file_names[0]
                try:
                    temp_dir = tempfile.mkdtemp(prefix=f"7z_verify_{os.getpid()}_")
                    archive.extract(path=temp_dir, targets=[test_name])

                    extracted_path = os.path.join(temp_dir, test_name)
                    if not os.path.exists(extracted_path):
                        return False

                    return True
                except Exception as e:
                    msg = str(e).lower()
                    err_type = type(e).__name__.lower()
                    pwd_keywords = [
                        "password", "wrong password", "bad password",
                        "incorrect password", "password required",
                        "passworderror", "crypt", "decrypt", "aes", "encrypted"
                    ]
                    if any(k in msg for k in pwd_keywords) or any(k in err_type for k in pwd_keywords):
                        return False
                    return False
        except py7zr.Bad7zFile:
            return False
        except Exception as e:
            msg = str(e).lower()
            err_type = type(e).__name__.lower()
            pwd_keywords = [
                "password", "wrong password", "bad password",
                "incorrect password", "password required",
                "passworderror", "crypt", "decrypt", "aes", "encrypted"
            ]
            if any(k in msg for k in pwd_keywords) or any(k in err_type for k in pwd_keywords):
                return False
            return False
        finally:
            if temp_dir and os.path.exists(temp_dir):
                try:
                    shutil.rmtree(temp_dir, ignore_errors=True)
                except Exception:
                    pass

    def _confirm_7z_password_hit(file_path, password, log_callback):
        try:
            if not verify_7z_password(file_path, password):
                return False

            second_ok = verify_7z_password(file_path, password)
            if second_ok:
                return True

            log_callback(f"[7Z校验回滚] ⚠ 命中回滚：{password} 二次严格校验未通过，继续尝试")
            return False
        except Exception as e:
            log_callback(f"[7Z校验回滚] ⚠ 命中回滚：{password} 二次严格校验异常({e})，继续尝试")
            return False
    
    def crack_7z_gpu_mode(file_path, charset_str, min_length, max_length, log_callback, progress_callback, stop_event, pause_event, **kwargs):
        try:
            from .gpu_accelerator import GPUAccelerator
            
            gpu_accelerator = kwargs.get('gpu_accelerator')
            
            if not gpu_accelerator:
                log_callback("[GPU] GPU加速器未传递，回退到CPU暴力破解模式")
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
                            if _confirm_7z_password_hit(file_path, password, log_callback):
                                log_callback(f"7Z文件破解成功（双重校验通过）！密码: {password}")
                                return {'success': True, 'password': password}
                        except Exception as e:
                            pass
                return {'success': False, 'message': '未找到密码'}
            
            if not gpu_accelerator.gpu_available:
                log_callback("[GPU] GPU不可用，回退到CPU暴力破解模式")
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
                            if verify_7z_password(file_path, password):
                                log_callback(f"7Z文件破解成功！密码: {password}")
                                return {'success': True, 'password': password}
                        except Exception as e:
                            pass
                return {'success': False, 'message': '未找到密码'}
            
            log_callback(f"[GPU加速] 启动GPU加速破解，充分利用显卡性能...")
            gpu_info = gpu_accelerator.get_gpu_info()
            if gpu_info:
                log_callback(f"[GPU信息] {gpu_info['name']} ({gpu_info['type'].upper()})")
            
            total = sum(len(charset_str) ** l for l in range(min_length, max_length + 1))
            attempt = 0
            batch_size = 20000
            
            password_generator = gpu_accelerator.generate_passwords_gpu(charset_str, min_length, max_length, batch_size)
            if password_generator is None:
                log_callback("[GPU错误] 密码生成器返回None，回退到CPU模式")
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
                            if verify_7z_password(file_path, password):
                                log_callback(f"7Z文件破解成功！密码: {password}")
                                return {'success': True, 'password': password}
                        except Exception as e:
                            pass
                return {'success': False, 'message': '未找到密码'}
            
            batch_count = 0
            for password_batch in password_generator:
                batch_count += 1
                
                if not password_batch:
                    continue
                if stop_event and stop_event.is_set():
                    log_callback("[GPU] 收到停止信号，破解中止。")
                    return {'success': False, 'message': '破解已停止'}
                
                if batch_count % 5 == 0 and not gpu_accelerator.is_safe_to_use():
                    log_callback(f"[GPU保护] GPU温度/使用率过高，暂停GPU加速")
                    time.sleep(2)
                    continue
                
                while pause_event and pause_event.is_set():
                    time.sleep(0.1)
                
                batch_start_attempt = attempt
                batch_start_time = time.time()
                
                if batch_count == 1 or batch_count % 10 == 0:
                    log_callback(f"[GPU] 开始验证批次 {batch_count}，包含 {len(password_batch)} 个密码")
                
                gpu_info_cache = None
                last_gpu_info_update = 0
                
                for idx, password in enumerate(password_batch):
                    if stop_event and stop_event.is_set():
                        log_callback("[GPU] 收到停止信号，破解中止。")
                        return {'success': False, 'message': '破解已停止'}
                    
                    while pause_event and pause_event.is_set():
                        time.sleep(0.1)
                        if stop_event and stop_event.is_set():
                            log_callback("[GPU] 暂停期间收到停止信号，破解中止。")
                            return {'success': False, 'message': '破解已停止'}
                    
                    attempt += 1
                    
                    if True:
                        current_time = time.time()
                        if current_time - last_gpu_info_update > 1.0:
                            gpu_info_cache = gpu_accelerator.get_gpu_info()
                            last_gpu_info_update = current_time
                        
                        temp_info = ""
                        try:
                            if gpu_info_cache:
                                temp = gpu_info_cache.get('temperature', 50)
                                temp_supported = gpu_info_cache.get('temp_supported', True)
                                if temp_supported and temp > 0:
                                    temp_info = f" | GPU温度: {temp}°C"
                        except Exception:
                            pass
                        elapsed = time.time() - batch_start_time if batch_start_time else 0
                        speed = (attempt - batch_start_attempt) / elapsed if elapsed > 0 else 0
                        progress_callback(attempt, total, f"GPU尝试: {password} [{attempt}/{total}] 速度: {speed:.1f} pwd/s{temp_info}")
                    
                    if attempt % 100 == 0:
                        elapsed = time.time() - batch_start_time
                        speed = (attempt - batch_start_attempt) / elapsed if elapsed > 0 else 0
                        percentage = (attempt * 100) // total if total > 0 else 0
                        log_callback(f"[GPU进度] 已尝试 {attempt}/{total} 个密码 ({percentage}%)，当前: {password}，速度: {speed:.1f} pwd/s")
                    
                    try:
                        is_correct = verify_7z_password(file_path, password)
                        
                        if is_correct:
                            if _confirm_7z_password_hit(file_path, password, log_callback):
                                if stop_event:
                                    stop_event.set()

                                log_callback(f"[GPU加速] ✅✅✅ 破解成功（双重校验通过）！密码: {password}")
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
                    except Exception as e:
                        pass
                
                batch_elapsed = time.time() - batch_start_time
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
                        if verify_7z_password(file_path, password):
                            log_callback(f"7Z文件破解成功！密码: {password}")
                            return {'success': True, 'password': password}
                    except Exception as e:
                        pass
            return {'success': False, 'message': '未找到密码'}
    
    if mode == "gpu":
        return crack_7z_gpu_mode(file_path, charset_str, min_length, max_length, log_callback, progress_callback, stop_event, pause_event, **kwargs)
    
    if mode == "brute":
        from .ordered_password_generator import AdvancedPasswordGenerator
        
        generator = AdvancedPasswordGenerator()
        total = generator.calculate_total_combinations(charset_str, min_length, max_length)
        
        start_position = 0
        if progress_data and 'current_position' in progress_data:
            start_position = int(progress_data.get('current_position', 0))
            if start_position > 0:
                log_callback(f"[继续破解] 从位置 {start_position} 继续破解（已跳过 {start_position} 个密码）")
        
        log_callback(f"[暴力破解] 单线程模式启动，总组合数: {total:,}")
        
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
        
        attempt = start_position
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

            attempt += 1
            
            if preview_callback and attempt % preview_sample_interval == 0:
                try:
                    preview_callback(password, "暴力破解", "有序生成器", charset_str)
                except:
                    pass

            if attempt % 10 == 0 or attempt == total:
                progress_callback(attempt, total, f"尝试: {password} [{attempt:,}/{total:,}]")

            try:
                if verify_7z_password(file_path, password):
                    if preview_callback:
                        try:
                            preview_callback(password, "暴力破解", "有序生成器", charset_str, success=True)
                        except:
                            pass
                    log_callback(f"[暴力破解] 7Z文件破解成功！密码: {password}")
                    progress_callback(attempt, total, f"✅ 已破解，密码: {password}")
                    return {'success': True, 'password': password}
            except Exception as e:
                log_callback(f"[错误] 尝试密码时异常: {e}")

        log_callback("[暴力破解] 7Z文件破解失败，未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    
    elif mode == "ai":
        log_callback("AI智能破解模式: 严格按照参数生成密码...")
        log_callback(f"参数: 字符集={charset}, 长度={min_length}-{max_length}")
        
        from .ai_predictor import AIPredictorEnhanced
        from .ordered_password_generator import OrderedPasswordGenerator
        
        predictor = AIPredictorEnhanced()
        generator = OrderedPasswordGenerator()
        
        charset_str = CHARSET_DICT.get(charset, string.ascii_lowercase)
        total_combinations = generator.calculate_total_combinations(charset_str, min_length, max_length)
        
        log_callback(f"将生成所有 {total_combinations:,} 个可能的密码组合（严格按照参数）")
        
        predictions = predictor.generate_ordered_passwords(charset, min_length, max_length, total_combinations)
        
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
        log_callback(f"已准备 {total_passwords:,} 个密码，开始尝试...")
        
        if is_generator:
            password_iter = iter(predictions)
            for _ in range(start_index):
                try:
                    next(password_iter)
                except StopIteration:
                    break
            passwords = password_iter
        else:
            passwords = predictions[start_index:]
        
        for password in passwords:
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
            if password_len < min_length or password_len > max_length:
                continue
            if not all(c in charset_str for c in password):
                continue
            
            attempt_count += 1
            
            if preview_callback:
                try:
                    preview_callback(password, "AI智能破解", "AI预测生成", charset_str)
                except:
                    pass
            
            progress_callback(attempt_count, total_passwords, f"AI尝试: {password} [{attempt_count:,}/{total_passwords:,}]")
            
            try:
                if verify_7z_password(file_path, password):
                    if preview_callback:
                        try:
                            preview_callback(password, "AI智能破解", "AI预测生成", charset_str, success=True)
                        except:
                            pass
                    log_callback(f"[AI智能破解] 破解成功！密码: {password}")
                    progress_callback(attempt_count, total_passwords, f"已破解，密码: {password}")
                    return {'success': True, 'password': password}
            except Exception as e:
                log_callback(f"[错误] 尝试密码时异常: {e}")
        log_callback("[AI智能破解] 未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    elif mode == "dict" or mode == "auto":
        try:
            from .zip_cracker import ENHANCED_DICTIONARY
        except ImportError:
            ENHANCED_DICTIONARY = []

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
        log_callback(f"[字典破解] 单线程模式启动，字典大小: {total_passwords}")

        attempt_count = 0
        for password in passwords:
            if stop_event and stop_event.is_set():
                return {'success': False, 'message': '破解已停止'}

            while pause_event and pause_event.is_set():
                if stop_event and stop_event.is_set():
                    return {'success': False, 'message': '破解已停止'}
                time.sleep(0.1)

            attempt_count += 1
            
            if preview_callback:
                try:
                    preview_callback(password, "字典破解", "用户字典" if wordlist else "内置字典", "")
                except:
                    pass

            if attempt_count == 1 or attempt_count % 10 == 0 or attempt_count == total_passwords:
                progress_callback(attempt_count, total_passwords, f"尝试密码: {password} (已尝试: {attempt_count})")

            try:
                if verify_7z_password(file_path, password):
                    if preview_callback:
                        try:
                            preview_callback(password, "字典破解", "用户字典" if wordlist else "内置字典", "", success=True)
                        except:
                            pass
                    log_callback(f"[字典破解] ✅ 7Z文件破解成功！密码: {password}")
                    progress_callback(attempt_count, total_passwords, f"✅ 已破解，密码: {password}")
                    return {'success': True, 'password': password}
            except Exception:
                pass

        log_callback("[字典破解] 7Z文件破解失败，未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    
    elif mode == "mask":
        if not mask:
            log_callback("错误: 掩码模式需要提供掩码")
            return {'success': False, 'message': '缺少掩码'}
        
        mask_chars = {
            '?l': string.ascii_lowercase,
            '?u': string.ascii_uppercase,
            '?d': string.digits,
            '?s': string.punctuation,
            '?a': string.ascii_letters + string.digits + string.punctuation,
            '?1': string.ascii_lowercase,
        }
        
        parsed_mask = []
        i = 0
        while i < len(mask):
            if i + 1 < len(mask) and mask[i] == '?' and mask[i+1] in 'ludsa1':
                parsed_mask.append(mask_chars.get(mask[i:i+2], mask[i]))
                i += 2
            else:
                parsed_mask.append(mask[i])
                i += 1
        
        total = 1
        for char in parsed_mask:
            if isinstance(char, str) and len(char) == 1:
                total *= 1
            else:
                total *= len(char)
        
        attempt = 0
        for combination in itertools.product(*parsed_mask):
            if stop_event and stop_event.is_set():
                log_callback("收到停止信号，破解中止。")
                return {'success': False, 'message': '破解已停止'}
            while pause_event and pause_event.is_set():
                time.sleep(0.1)
            password = ''.join(combination)
            attempt += 1
            
            if preview_callback:
                try:
                    preview_callback(password, "掩码破解", "掩码生成", mask)
                except:
                    pass
            
            if attempt % 100 == 0 or attempt == total:
                progress_callback(attempt, total, f"尝试: {password} [{attempt}/{total}]")
            try:
                if verify_7z_password(file_path, password):
                    if preview_callback:
                        try:
                            preview_callback(password, "掩码破解", "掩码生成", mask, success=True)
                        except:
                            pass
                    log_callback(f"7Z文件破解成功！密码: {password}")
                    return {'success': True, 'password': password}
            except Exception as e:
                pass
        log_callback("7Z文件破解失败，未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    
    else:
        log_callback(f"错误: 不支持的破解模式: {mode}")
        return {'success': False, 'message': f'不支持的破解模式: {mode}'} 