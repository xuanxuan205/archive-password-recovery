import zipfile
import os
import time
import threading
import itertools
import string
import inspect
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing

from .constants import (
    ENHANCED_DICTIONARY,
    YEARS,
    COMMON_DATES,
    REPLACEMENT_RULES,
    CHARSET_DICT,
    MASK_CHARSETS
)

def generate_rule_passwords(base_words):
    generated_passwords = set(base_words)

    for word in base_words:
        for year in YEARS:
            generated_passwords.add(word + year)
            generated_passwords.add(year + word)
        for date in COMMON_DATES:
            generated_passwords.add(word + date)
            generated_passwords.add(date + word)

        if len(word) > 0:
            generated_passwords.add(word[0].upper() + word[1:])

        for char in "!@#$%^":
            generated_passwords.add(word + char)
            generated_passwords.add(char + word)

        temp_word = list(word)
        for i, char in enumerate(temp_word):
            if char in REPLACEMENT_RULES:
                for replacement in REPLACEMENT_RULES[char]:
                    original_char = temp_word[i]
                    temp_word[i] = replacement
                    generated_passwords.add("".join(temp_word))
                    temp_word[i] = original_char

    return sorted(list(generated_passwords))

def generate_mask_passwords(mask):
    charsets = {
        '?l': string.ascii_lowercase,
        '?u': string.ascii_uppercase,
        '?d': string.digits,
        '?s': string.punctuation,
        '?a': string.ascii_letters + string.digits + string.punctuation
    }

    parsed_mask_components = []
    i = 0
    while i < len(mask):
        if mask[i] == '?' and i + 1 < len(mask):
            char_code = mask[i:i+2]
            if char_code in charsets:
                parsed_mask_components.append(charsets[char_code])
                i += 2
            else:
                parsed_mask_components.append(mask[i])
                i += 1
        else:
            parsed_mask_components.append(mask[i])
            i += 1

    for combination in itertools.product(*parsed_mask_components):
        yield "".join(combination)

def verify_zip_password(file_path, password):
    try:
        with zipfile.ZipFile(file_path, 'r') as zf:
            first_info = None
            for info in zf.infolist():
                if not info.is_dir():
                    first_info = info
                    break

            if first_info is None:
                return True

            try:
                with zf.open(first_info, pwd=password.encode()) as f:
                    _ = f.read(1024)
                return True
            except RuntimeError as e:
                msg = str(e).lower()
                if "password" in msg or "bad password" in msg or "encrypted" in msg:
                    return False
                return False
            except zipfile.BadZipFile:
                return False
            except Exception as e:
                msg = str(e).lower()
                if "password" in msg or "encrypted" in msg:
                    return False
                return False
    except zipfile.BadZipFile:
        return False
    except Exception:
        return False

def crack_gpu_mode(file_path, charset_str, min_length, max_length, log_callback, progress_callback, stop_event, pause_event, **kwargs):
    try:
        from .gpu_accelerator import GPUAccelerator
        
        gpu_accelerator = kwargs.get('gpu_accelerator')
        if not gpu_accelerator or not gpu_accelerator.gpu_available:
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
                        if verify_zip_password(file_path, password):
                            log_callback(f"[暴力破解] 破解成功！密码: {password}")
                            progress_callback(attempt, total, f"已破解，密码: {password}")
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
        batch_size = 10000
        
        batch_count = 0
        for password_batch in gpu_accelerator.generate_passwords_gpu(charset_str, min_length, max_length, batch_size):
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
                
                attempt += 1
                
                if attempt % 10 == 0 or attempt == total or attempt == 1:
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
                
                try:
                    is_correct = verify_zip_password(file_path, password)
                    
                    if is_correct:
                        if stop_event:
                            stop_event.set()
                        
                        log_callback(f"[GPU加速] ✅✅✅ 破解成功！密码: {password}")
                        log_callback(f"[GPU加速] 尝试次数: {attempt}/{total}")
                        progress_callback(attempt, total, f"✅ 已破解，密码: {password}")
                        try:
                            import sys
                            if hasattr(sys, 'app') and sys.app:
                                sys.app.processEvents()
                        except:
                            pass
                        return {'success': True, 'password': password}
                except Exception as e:
                    pass
            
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
                    if verify_zip_password(file_path, password):
                        log_callback(f"[暴力破解] 破解成功！密码: {password}")
                        progress_callback(attempt, total, f"已破解，密码: {password}")
                        return {'success': True, 'password': password}
                except Exception as e:
                    pass
        return {'success': False, 'message': '未找到密码'}

def crack(file_path, mode, log_callback, progress_callback, min_length=1, max_length=8, charset="all", mask=None, wordlist=None, progress_data=None, stop_event=None, pause_event=None, preview_callback=None, **kwargs):
    log_callback(f"开始破解ZIP文件: {file_path}, 模式: {mode}")
    import string
    charset_str = CHARSET_DICT.get(charset, string.ascii_lowercase)
    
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

        log_callback(f"[暴力破解] 启动顺序暴力破解，总组合数: {total:,}，将逐个密码实时显示。")

        password_iter = generator.generate_ordered_passwords_generator(
            charset_str, min_length, max_length, 0
        )

        skipped = 0
        while skipped < start_position:
            try:
                next(password_iter)
                skipped += 1
            except StopIteration:
                break

        attempt = start_position
        preview_sample_interval = 1

        for password in password_iter:
            if stop_event and stop_event.is_set():
                log_callback("[暴力破解] 收到停止信号，破解中止。")
                return {'success': False, 'message': '破解已停止'}

            while pause_event and pause_event.is_set():
                if stop_event and stop_event.is_set():
                    log_callback("[暴力破解] 暂停期间收到停止信号，破解中止。")
                    return {'success': False, 'message': '破解已停止'}
                time.sleep(0.1)

            attempt += 1

            if preview_callback and attempt % preview_sample_interval == 0:
                try:
                    preview_callback(password, "暴力破解", "有序生成器", charset_str)
                except:
                    pass

            if attempt % 10 == 0 or attempt == total:
                progress_callback(attempt, total, f"尝试: {password} [{attempt:,}/{total:,}]")

            try:
                if verify_zip_password(file_path, password):
                    if preview_callback:
                        try:
                            preview_callback(password, "暴力破解", "有序生成器", charset_str, success=True)
                        except:
                            pass
                    log_callback(f"[暴力破解] ✅ ZIP文件破解成功！密码: {password}")
                    progress_callback(attempt, total, f"✅ 已破解，密码: {password}")
                    return {'success': True, 'password': password}
            except Exception:
                pass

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
            attempt = 0
            for pwd_tuple in itertools.product(*charset_list):
                if stop_event and stop_event.is_set():
                    log_callback("收到停止信号，破解中止。")
                    return {'success': False, 'message': '破解已停止'}
                while pause_event and pause_event.is_set():
                    time.sleep(0.1)
                password = ''.join(pwd_tuple)
                attempt += 1
                
                if preview_callback:
                    try:
                        preview_callback(password, "掩码破解", "掩码生成", mask)
                    except:
                        pass
                
                if attempt % 100 == 0 or attempt == total:
                    progress_callback(attempt, total, f"掩码: {password} [{attempt}/{total}]")
                try:
                    if verify_zip_password(file_path, password):
                        if preview_callback:
                            try:
                                preview_callback(password, "掩码破解", "掩码生成", mask, success=True)
                            except:
                                pass
                        log_callback(f"[掩码破解] 破解成功！密码: {password}")
                        progress_callback(attempt, total, f"已破解，密码: {password}")
                        return {'success': True, 'password': password}
                except Exception as e:
                    log_callback(f"[错误] 尝试密码时异常: {e}")
            log_callback("[掩码破解] 未找到密码。")
            return {'success': False, 'message': '未找到密码'}
    elif mode == "dict" or mode == "auto":
        if wordlist and os.path.exists(wordlist):
            try:
                with open(wordlist, 'r', encoding='utf-8', errors='ignore') as f:
                    passwords = [line.strip() for line in f if line.strip()]
                passwords = sorted(list(set(passwords)))
                log_callback(f"[字典破解] 使用用户字典: {wordlist}")
            except Exception as e:
                log_callback(f"加载外部字典失败: {e}")
                passwords = sorted(list(set(ENHANCED_DICTIONARY)))
                log_callback("[字典破解] 已回退到内置字典")
        else:
            base_words = sorted(list(set(ENHANCED_DICTIONARY)))
            extras = set()
            years = [str(y) for y in range(2018, 2027)]
            suffixes = ["", "1", "12", "123", "1234", "!", "@", "#", "2024", "2025", "2026"]

            common_roots = [
                "admin", "root", "user", "test", "demo", "pass", "password", "qwer", "qwerty",
                "abc", "abc123", "love", "iloveyou", "welcome", "hello", "china", "woaini"
            ]

            for r in common_roots:
                for s in suffixes:
                    p = f"{r}{s}"
                    if 1 <= len(p) <= 16:
                        extras.add(p)

            for w in base_words:
                if not w or len(w) > 12:
                    continue
                extras.add(w)
                for y in years:
                    p1 = f"{w}{y}"
                    p2 = f"{y}{w}"
                    if len(p1) <= 16:
                        extras.add(p1)
                    if len(p2) <= 16:
                        extras.add(p2)
                for s in ["1", "12", "123", "!", "@", "#"]:
                    p = f"{w}{s}"
                    if len(p) <= 16:
                        extras.add(p)

            passwords = sorted(list(extras))
            log_callback(f"[字典破解] 未选择外部字典，使用增强内置字典（基础{len(base_words)}条，扩展后{len(passwords)}条）")
        total_passwords = len(passwords)
        log_callback(f"[字典破解] 已启动（后台运行中），字典大小: {total_passwords}")
        
        attempt_lock = threading.Lock()
        attempt_count = [0]
        found_password = [None]
        
        def verify_password_batch(passwords_batch):
            if found_password[0] or (stop_event and stop_event.is_set()):
                return None
            
            for password in passwords_batch:
                if found_password[0] or (stop_event and stop_event.is_set()):
                    return None
                
                while pause_event and pause_event.is_set():
                    if stop_event and stop_event.is_set():
                        return None
                    time.sleep(0.1)
                
                if preview_callback:
                    try:
                        preview_callback(password, "字典破解", "用户字典" if wordlist else "内置字典", "")
                    except:
                        pass
                
                try:
                    if verify_zip_password(file_path, password):
                        if preview_callback:
                            try:
                                preview_callback(password, "字典破解", "用户字典" if wordlist else "内置字典", "", success=True)
                            except:
                                pass
                        found_password[0] = password
                        if stop_event:
                            stop_event.set()
                        return password
                except Exception:
                    pass
            
            with attempt_lock:
                attempt_count[0] += len(passwords_batch)
                current_count = attempt_count[0]
                if current_count % 100 == 0 or current_count == total_passwords:
                    progress_callback(current_count, total_passwords, f"尝试密码: {passwords_batch[-1] if passwords_batch else ''} (已尝试: {current_count})")
            
            return None
        
        max_workers = min(multiprocessing.cpu_count(), 8)
        batch_size = 50
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            
            password_batch = []
            for password in passwords:
                if found_password[0] or (stop_event and stop_event.is_set()):
                    break
                
                password_batch.append(password)
                
                if len(password_batch) >= batch_size:
                    future = executor.submit(verify_password_batch, password_batch.copy())
                    futures.append(future)
                    password_batch = []
            
            if password_batch and not found_password[0] and not (stop_event and stop_event.is_set()):
                future = executor.submit(verify_password_batch, password_batch)
                futures.append(future)
            
            for future in as_completed(futures):
                if found_password[0] or (stop_event and stop_event.is_set()):
                    break
                
                result = future.result()
                if result:
                    log_callback(f"[多线程字典破解] ✅ ZIP文件破解成功！密码: {result}")
                    progress_callback(attempt_count[0], total_passwords, f"✅ 已破解，密码: {result}")
                    return {'success': True, 'password': result}
        
        if found_password[0]:
            log_callback(f"[多线程字典破解] ✅ ZIP文件破解成功！密码: {found_password[0]}")
            progress_callback(attempt_count[0], total_passwords, f"✅ 已破解，密码: {found_password[0]}")
            return {'success': True, 'password': found_password[0]}
        
        log_callback("ZIP文件破解失败，未找到密码。")
        return {'success': False, 'message': '未找到密码'}
    elif mode == "ai":
        log_callback("ZIP文件不支持AI智能破解模式")
        log_callback("AI智能破解仅支持7Z、RAR等格式")
        return {'success': False, 'message': 'ZIP文件不支持AI智能破解'}
        
    elif mode == "hashcat":
        log_callback("调用 Hashcat 引擎进行破解...")
        return {'success': False, 'message': 'Hashcat 引擎未集成'}
    elif mode == "john":
        log_callback("调用 John the Ripper 引擎进行破解...")
        return {'success': False, 'message': 'John the Ripper 引擎未集成'}
    else:
        log_callback(f"未知或不支持的破解模式: {mode}")
        return {'success': False, 'message': '未知模式'}

    attempt_count = 0
    if password_iterator is None:
        return {'success': False, 'message': '密码迭代器未初始化'}

    for password in password_iterator:
        if isinstance(password, tuple):
            password = "".join(password)

        if stop_event and stop_event.is_set():
            log_callback("ZIP破解已停止。")
            return {'success': False, 'message': '破解已停止'}
        
        if pause_event and pause_event.is_set():
            while pause_event.is_set():
                time.sleep(0.1)
                if stop_event and stop_event.is_set():
                    log_callback("ZIP破解已停止。")
                    return {'success': False, 'message': '破解已停止'}

        attempt_count += 1
        progress_callback(attempt_count, total_passwords, f"尝试密码: {password} (已尝试: {attempt_count})")
        
        if verify_zip_password(file_path, password):
            log_callback(f"ZIP文件破解成功！密码: {password}")
            return {'success': True, 'password': password}
        
    log_callback("ZIP文件破解失败，未找到密码。")
    return {'success': False, 'message': '未找到密码'}

def crack_zip_bruteforce(file_path, update_progress_callback, stop_event, pause_event, log_callback, min_length=1, max_length=8, charset_name="all"):
    import string, time
    from itertools import product

    common_passwords = ["123456", "password", "admin", "qwerty", "abc123", "111111"]
    for pwd in common_passwords:
        if stop_event.is_set():
            log_callback("收到停止信号，破解中止。")
            return None
        try:
            if verify_zip_password(file_path, pwd):
                log_callback(f"优先破解成功，密码：{pwd}")
                update_progress_callback(1, 1, f"已破解，密码：{pwd}")
                return pwd
        except Exception as e:
            log_callback(f"[错误] 优先密码尝试异常: {e}")

    charset_dict = {
        "numeric": string.digits,
        "lowercase": string.ascii_lowercase,
        "uppercase": string.ascii_uppercase,
        "mixed": string.ascii_letters,
        "all": string.ascii_letters + string.digits + string.punctuation,
        "数字": string.digits,
        "小写字母": string.ascii_lowercase,
        "大写字母": string.ascii_uppercase,
        "小写字母+大写字母": string.ascii_letters,
        "字母": string.ascii_letters,
        "符号": string.punctuation,
    }
    charset = charset_dict.get(charset_name, string.digits)
    total = sum(len(charset) ** l for l in range(min_length, max_length + 1))
    attempt = 0
    start_time = time.time()

    for length in range(min_length, max_length + 1):
        for pwd_tuple in product(charset, repeat=length):
            if stop_event.is_set():
                log_callback("收到停止信号，破解中止。")
                return None
            while pause_event.is_set():
                time.sleep(0.1)
            password = ''.join(pwd_tuple)
            attempt += 1
            if attempt % 100 == 0 or attempt == total:
                elapsed = time.time() - start_time
                speed = attempt / elapsed if elapsed > 0 else 0
                remain = total - attempt
                eta = remain / speed if speed > 0 else -1
                eta_str = f"{int(eta)}s" if eta >= 0 else "--"
                percent = attempt * 100 // total if total > 0 else 0
                update_progress_callback(attempt, total, f"尝试: {password} [{attempt}/{total}] 进度: {percent}% 速度: {speed:.1f}/s 剩余: {remain} 预计: {eta_str}")
                log_callback(f"[暴力破解] 已尝试{attempt}个密码")
            if attempt % 500 == 0:
                time.sleep(0.001)
            try:
                if verify_zip_password(file_path, password):
                    log_callback(f"[暴力破解] 破解成功！密码: {password}")
                    update_progress_callback(attempt, total, f"已破解，密码: {password}")
                    stop_event.set()
                    return password
            except Exception as e:
                log_callback(f"[错误] 尝试密码时异常: {e}")
    log_callback("[暴力破解] 未找到密码。")
    return None 