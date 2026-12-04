
import time
import threading
import os
import string
import itertools
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing
import PyPDF2

from .constants import ENHANCED_DICTIONARY, CHARSET_DICT

def crack(file_path, mode, log_callback, progress_callback, min_length=1, max_length=8, charset="all", mask=None, wordlist=None, progress_data=None, stop_event=None, pause_event=None, **kwargs):
    log_callback(f"PDF破解模块: {file_path}, 模式: {mode}")
    progress_callback(0, 100, "PDF破解初始化...")
    
    try:
        import PyPDF2
        import itertools
        
        if not hasattr(PyPDF2, 'PdfReader'):
            log_callback("错误: PyPDF2模块不可用，无法进行PDF破解")
            return {'success': False, 'message': '缺少PyPDF2模块'}
        
        def verify_pdf_password(file_path, password):
            try:
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    if reader.is_encrypted:
                        if reader.decrypt(password):
                            return True
                    return False
            except:
                return False
        
        if mode == "ai":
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
            
            attempt_count = 0
            log_callback(f"已准备 {total_passwords:,} 个密码，开始尝试...")
            
            for password in predictions:
                if stop_event and stop_event.is_set():
                    log_callback("AI破解已停止。")
                    return {'success': False, 'message': '破解已停止'}
                if pause_event and pause_event.is_set():
                    while pause_event.is_set():
                        time.sleep(0.1)
                        if stop_event and stop_event.is_set():
                            log_callback("AI破解已停止。")
                            return {'success': False, 'message': '破解已停止'}
                attempt_count += 1
                if attempt_count % 100 == 0 or attempt_count == total_passwords:
                    progress_callback(attempt_count, total_passwords, f"AI尝试: {password} [{attempt_count}/{total_passwords}]")
                try:
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file, password=password)
                        if pdf_reader.is_encrypted:
                            if pdf_reader.decrypt(password):
                                log_callback(f"[AI智能破解] 破解成功！密码: {password}")
                                progress_callback(attempt_count, total_passwords, f"已破解，密码: {password}")
                                return {'success': True, 'password': password}
                except Exception:
                    pass
            log_callback("[AI智能破解] 未找到密码。")
            return {'success': False, 'message': '未找到密码'}
        
        if mode == "dict" or mode == "auto":
            passwords = set(ENHANCED_DICTIONARY)
            if wordlist and os.path.exists(wordlist):
                try:
                    with open(wordlist, 'r', encoding='utf-8', errors='ignore') as f:
                        passwords.update([line.strip() for line in f if line.strip()])
                except Exception as e:
                    log_callback(f"加载外部字典失败: {e}")
            passwords = list(passwords)
            total_passwords = len(passwords)
            log_callback(f"[多线程优化] 启动多线程字典破解，字典大小: {total_passwords}，线程数: {min(multiprocessing.cpu_count(), 8)}")
            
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
                    
                    try:
                        if verify_pdf_password(file_path, password):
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
                        progress_callback(current_count, total_passwords, f"尝试密码: {passwords_batch[-1] if passwords_batch else ''}")
                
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
                        log_callback(f"[多线程字典破解] ✅ PDF文件破解成功！密码: {result}")
                        progress_callback(attempt_count[0], total_passwords, f"✅ 已破解，密码: {result}")
                        return {'success': True, 'password': result}
            
            if found_password[0]:
                log_callback(f"[多线程字典破解] ✅ PDF文件破解成功！密码: {found_password[0]}")
                progress_callback(attempt_count[0], total_passwords, f"✅ 已破解，密码: {found_password[0]}")
                return {'success': True, 'password': found_password[0]}
        
        elif mode == "brute":
            charset_str = ""
            if "小写字母+数字" in charset:
                charset_str += string.ascii_lowercase + string.digits
            elif "大写字母+数字" in charset:
                charset_str += string.ascii_uppercase + string.digits
            elif "小写字母+符号" in charset:
                charset_str += string.ascii_lowercase + string.punctuation
            elif "大写字母+符号" in charset:
                charset_str += string.ascii_uppercase + string.punctuation
            elif "数字+小写字母" in charset:
                charset_str += string.digits + string.ascii_lowercase
            elif "数字+大写字母" in charset:
                charset_str += string.digits + string.ascii_uppercase
            elif "符号+小写字母" in charset:
                charset_str += string.punctuation + string.ascii_lowercase
            elif "符号+大写字母" in charset:
                charset_str += string.punctuation + string.ascii_uppercase
            else:
                if "数字" in charset or charset == "数字":
                    charset_str += string.digits
                if "小写字母+大写字母" in charset:
                    charset_str += string.ascii_letters
                elif "小写字母" in charset and "大写字母" not in charset:
                    charset_str += string.ascii_lowercase
                if "大写字母" in charset and "小写字母+大写字母" not in charset:
                    charset_str += string.ascii_uppercase
                if "字母" in charset and charset != "小写字母" and charset != "大写字母" and "小写字母+大写字母" not in charset:
                    charset_str += string.ascii_letters
                if "符号" in charset:
                    charset_str += string.punctuation
            
            charset_str = "".join(sorted(set(charset_str)))
            total_combinations = sum(len(charset_str) ** i for i in range(min_length, max_length + 1))
            log_callback(f"[多线程优化] 启动多线程暴力破解，线程数: {min(multiprocessing.cpu_count(), 8)}")
            log_callback(f"PDF暴力破解: 字符集 {charset_str}, 长度 {min_length}-{max_length}, 总组合 {total_combinations}")
            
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
                    
                    try:
                        if verify_pdf_password(file_path, password):
                            found_password[0] = password
                            if stop_event:
                                stop_event.set()
                            return password
                    except Exception:
                        pass
                
                with attempt_lock:
                    attempt_count[0] += len(passwords_batch)
                    current_count = attempt_count[0]
                    if current_count % 100 == 0 or current_count == total_combinations:
                        progress_callback(current_count, total_combinations, f"尝试密码: {passwords_batch[-1] if passwords_batch else ''}")
                
                return None
            
            max_workers = min(multiprocessing.cpu_count(), 8)
            batch_size = 50
            
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = []
                
                password_batch = []
                for length in range(min_length, max_length + 1):
                    for guess in itertools.product(charset_str, repeat=length):
                        if found_password[0] or (stop_event and stop_event.is_set()):
                            break
                        
                        password = ''.join(guess)
                        password_batch.append(password)
                        
                        if len(password_batch) >= batch_size:
                            future = executor.submit(verify_password_batch, password_batch.copy())
                            futures.append(future)
                            password_batch = []
                    
                    if found_password[0] or (stop_event and stop_event.is_set()):
                        break
                
                if password_batch and not found_password[0] and not (stop_event and stop_event.is_set()):
                    future = executor.submit(verify_password_batch, password_batch)
                    futures.append(future)
                
                for future in as_completed(futures):
                    if found_password[0] or (stop_event and stop_event.is_set()):
                        break
                    
                    result = future.result()
                    if result:
                        log_callback(f"[多线程暴力破解] ✅ PDF文件破解成功！密码: {result}")
                        progress_callback(attempt_count[0], total_combinations, f"✅ 已破解，密码: {result}")
                        return {'success': True, 'password': result}
            
            if found_password[0]:
                log_callback(f"[多线程暴力破解] ✅ PDF文件破解成功！密码: {found_password[0]}")
                progress_callback(attempt_count[0], total_combinations, f"✅ 已破解，密码: {found_password[0]}")
                return {'success': True, 'password': found_password[0]}
        
        log_callback("PDF文件破解失败，未找到密码。")
        return {'success': False, 'message': '未找到密码'}
        
    except ImportError:
        log_callback("错误: 未安装PyPDF2模块，无法进行PDF破解")
        return {'success': False, 'message': '缺少PyPDF2模块'}
    except Exception as e:
        log_callback(f"PDF破解过程中发生错误: {e}")
        return {'success': False, 'message': f'破解错误: {e}'} 
