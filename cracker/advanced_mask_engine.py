
import zipfile
import os
import time
import threading
import itertools
import string
import hashlib
import pickle
from typing import Dict, List, Set, Optional, Tuple, Generator
from concurrent.futures import ThreadPoolExecutor, as_completed
import queue
import multiprocessing
from dataclasses import dataclass
import re

@dataclass
class MaskPattern:
    pattern: str
    charset: str
    length: int
    complexity: float
    probability: float

class AdvancedMaskEngine:
    
    def __init__(self):
        self.charsets = {
            '?l': string.ascii_lowercase,
            '?u': string.ascii_uppercase,
            '?d': string.digits,
            '?s': string.punctuation,
            '?a': string.ascii_letters + string.digits + string.punctuation,
            '?n': string.digits,
            '?c': string.ascii_lowercase,
            '?C': string.ascii_uppercase,
            '?p': string.punctuation,
            '?b': string.ascii_letters,
            '?h': '0123456789abcdef',
            '?H': '0123456789ABCDEF',
            '?x': '0123456789abcdefABCDEF',
            '?w': ' \t\n\r\v\f',
            '?k': '!@#$%^&*()_+-=[]{}|;:,.<>?',
            '?y': 'aeiou',
            '?Y': 'bcdfghjklmnpqrstvwxyz',
            '?z': '0123456789',
            '?Z': 'abcdefghijklmnopqrstuvwxyz',
        }
        
        self.smart_charsets = {
            '?1': '123456789',
            '?2': 'abcdefghijklmnopqrstuvwxyz',
            '?3': 'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
            '?4': '!@#$%^&*()_+-=',
            '?5': '0123456789',
            '?6': 'abcdefghijklmnopqrstuvwxyz0123456789',
            '?7': 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
            '?8': 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ',
            '?9': 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
        }
        
        self.pattern_analyzer = PasswordPatternAnalyzer()
        
        self.cache_file = "mask_cache.pkl"
        self.password_cache = self.load_cache()
        
        self.batch_size = 1000
        self.max_workers = min(multiprocessing.cpu_count(), 8)
        self.chunk_size = 10000
        
        self.stats = {
            'attempts': 0,
            'cache_hits': 0,
            'patterns_tried': 0,
            'start_time': None
        }

    def load_cache(self) -> Dict[str, bool]:
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, 'rb') as f:
                    return pickle.load(f)
        except Exception:
            pass
        return {}

    def save_cache(self):
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self.password_cache, f)
        except Exception:
            pass

    def parse_mask(self, mask: str) -> List[str]:
        charset_list = []
        i = 0
        
        while i < len(mask):
            if mask[i] == '?' and i + 1 < len(mask):
                char_code = mask[i:i+2]
                if char_code in self.charsets:
                    charset_list.append(self.charsets[char_code])
                    i += 2
                elif char_code in self.smart_charsets:
                    charset_list.append(self.smart_charsets[char_code])
                    i += 2
                else:
                    charset_list.append(mask[i])
                    i += 1
            else:
                charset_list.append(mask[i])
                i += 1
                
        return charset_list

    def optimize_mask_order(self, mask: str) -> List[str]:
        charset_list = self.parse_mask(mask)
        
        complexities = []
        for i, charset in enumerate(charset_list):
            if isinstance(charset, str) and len(charset) > 1:
                complexity = self.calculate_charset_complexity(charset)
                complexities.append((i, complexity, charset))
            else:
                complexities.append((i, 1, charset))
        
        complexities.sort(key=lambda x: x[1])
        
        return [charset for _, _, charset in complexities]

    def calculate_charset_complexity(self, charset: str) -> float:
        if not charset:
            return 0
        
        weights = {
            'digit': 1.0,
            'lower': 1.2,
            'upper': 1.5,
            'special': 2.0
        }
        
        complexity = 0
        for char in charset:
            if char.isdigit():
                complexity += weights['digit']
            elif char.islower():
                complexity += weights['lower']
            elif char.isupper():
                complexity += weights['upper']
            else:
                complexity += weights['special']
        
        return complexity / len(charset)

    def generate_smart_passwords(self, mask: str) -> Generator[str, None, None]:
        charset_list = self.optimize_mask_order(mask)
        
        for combination in itertools.product(*charset_list):
            password = ''.join(combination)
            
            if password in self.password_cache:
                self.stats['cache_hits'] += 1
                continue
                
            yield password

    def verify_zip_password(self, file_path: str, password: str) -> bool:
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                for name in zf.namelist():
                    zf.read(name, pwd=password.encode())
            return True
        except Exception:
            return False

    def batch_verify_passwords(self, file_path: str, passwords: List[str]) -> Optional[str]:
        for password in passwords:
            if self.verify_zip_password(file_path, password):
                return password
        return None

    def parallel_mask_crack(self, file_path: str, mask: str, 
                          log_callback, progress_callback, 
                          stop_event=None, pause_event=None) -> Optional[str]:
        charset_list = self.parse_mask(mask)
        total_combinations = 1
        for charset in charset_list:
            if isinstance(charset, str):
                total_combinations *= len(charset)
        
        if total_combinations > 100000000:
            log_callback(f"警告: 掩码 {mask} 将生成 {total_combinations:,} 个组合，可能需要很长时间")
        
        self.stats['start_time'] = time.time()
        self.stats['attempts'] = 0
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = []
            password_queue = queue.Queue()
            
            batch = []
            for password in self.generate_smart_passwords(mask):
                if stop_event and stop_event.is_set():
                    return None
                
                while pause_event and pause_event.is_set():
                    time.sleep(0.1)
                
                batch.append(password)
                self.stats['attempts'] += 1
                
                if len(batch) >= self.batch_size:
                    future = executor.submit(self.batch_verify_passwords, file_path, batch)
                    futures.append(future)
                    batch = []
                
                if self.stats['attempts'] % 10000 == 0:
                    elapsed = time.time() - self.stats['start_time']
                    rate = self.stats['attempts'] / elapsed if elapsed > 0 else 0
                    progress_callback(
                        self.stats['attempts'], 
                        total_combinations, 
                        f"掩码破解: {password} [{self.stats['attempts']:,}/{total_combinations:,}] "
                        f"速度: {rate:.0f}/s"
                    )
            
            if batch:
                future = executor.submit(self.batch_verify_passwords, file_path, batch)
                futures.append(future)
            
            for future in as_completed(futures):
                if stop_event and stop_event.is_set():
                    return None
                
                result = future.result()
                if result:
                    return result
        
        return None

    def intelligent_mask_suggestions(self, file_path: str) -> List[str]:
        suggestions = []
        
        filename = os.path.basename(file_path)
        name_parts = re.split(r'[._-]', filename)
        
        for part in name_parts:
            if part.isdigit():
                suggestions.append('?d' * len(part))
            elif part.isalpha():
                if part.islower():
                    suggestions.append('?l' * len(part))
                elif part.isupper():
                    suggestions.append('?u' * len(part))
                else:
                    suggestions.append('?a' * len(part))
            else:
                suggestions.append('?a' * len(part))
        
        common_patterns = [
            '?l?l?l?l?d?d?d?d',
            '?u?l?l?l?d?d?d',
            '?l?l?l?l?l?d?d?d',
            '?d?d?d?d?d?d?d?d',
            '?l?l?l?l?l?l?l?l',
            '?u?l?l?l?l?d?d?d',
            '?l?l?l?d?d?d?d',
            '?u?l?l?d?d?d?d',
        ]
        
        suggestions.extend(common_patterns)
        return suggestions

    def analyze_file_pattern(self, file_path: str) -> Dict[str, any]:
        analysis = {
            'filename': os.path.basename(file_path),
            'extension': os.path.splitext(file_path)[1],
            'size': os.path.getsize(file_path),
            'suggested_masks': [],
            'complexity_score': 0
        }
        
        filename = analysis['filename']
        
        numbers = re.findall(r'\d+', filename)
        for num in numbers:
            analysis['suggested_masks'].append('?d' * len(num))
        
        letters = re.findall(r'[a-zA-Z]+', filename)
        for letter in letters:
            if letter.islower():
                analysis['suggested_masks'].append('?l' * len(letter))
            elif letter.isupper():
                analysis['suggested_masks'].append('?u' * len(letter))
            else:
                analysis['suggested_masks'].append('?a' * len(letter))
        
        return analysis

class PasswordPatternAnalyzer:
    
    def __init__(self):
        self.common_patterns = {
            'numeric': r'^\d+$',
            'alphabetic': r'^[a-zA-Z]+$',
            'alphanumeric': r'^[a-zA-Z0-9]+$',
            'mixed_case': r'^(?=.*[a-z])(?=.*[A-Z])[a-zA-Z0-9]+$',
            'with_special': r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?]'
        }
    
    def analyze_pattern(self, password: str) -> Dict[str, any]:
        analysis = {
            'length': len(password),
            'has_digits': any(c.isdigit() for c in password),
            'has_lowercase': any(c.islower() for c in password),
            'has_uppercase': any(c.isupper() for c in password),
            'has_special': any(c in string.punctuation for c in password),
            'pattern_type': 'unknown'
        }
        
        if re.match(self.common_patterns['numeric'], password):
            analysis['pattern_type'] = 'numeric'
        elif re.match(self.common_patterns['alphabetic'], password):
            analysis['pattern_type'] = 'alphabetic'
        elif re.match(self.common_patterns['alphanumeric'], password):
            analysis['pattern_type'] = 'alphanumeric'
        elif re.match(self.common_patterns['mixed_case'], password):
            analysis['pattern_type'] = 'mixed_case'
        elif re.search(self.common_patterns['with_special'], password):
            analysis['pattern_type'] = 'with_special'
        
        return analysis

def crack_with_advanced_mask(file_path: str, mask: str, 
                           log_callback, progress_callback,
                           stop_event=None, pause_event=None) -> Optional[str]:
    engine = AdvancedMaskEngine()
    
    log_callback(f"启动高级掩码破解引擎")
    log_callback(f"掩码: {mask}")
    log_callback(f"并行线程数: {engine.max_workers}")
    
    analysis = engine.analyze_file_pattern(file_path)
    log_callback(f"文件分析: {analysis['filename']} (大小: {analysis['size']:,} 字节)")
    
    suggestions = engine.intelligent_mask_suggestions(file_path)
    if suggestions:
        log_callback(f"智能掩码建议: {', '.join(suggestions[:5])}")
    
    result = engine.parallel_mask_crack(
        file_path, mask, log_callback, progress_callback, 
        stop_event, pause_event
    )
    
    engine.save_cache()
    
    if engine.stats['start_time']:
        elapsed = time.time() - engine.stats['start_time']
        rate = engine.stats['attempts'] / elapsed if elapsed > 0 else 0
        log_callback(f"破解统计: 尝试 {engine.stats['attempts']:,} 次, "
                    f"缓存命中 {engine.stats['cache_hits']:,} 次, "
                    f"耗时 {elapsed:.1f} 秒, 速度 {rate:.0f}/s")
    
    return result 