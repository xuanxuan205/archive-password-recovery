
import itertools
import string
import re
import time
import threading
from typing import List, Dict, Any, Iterator, Union, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from collections import deque
import hashlib

MAX_PASSWORDS_IN_MEMORY = 1000000
DEFAULT_BATCH_SIZE = 10000


class AdvancedPasswordGenerator:
    
    def __init__(self):
        self.charsets = {
            '?l': string.ascii_lowercase,
            '?u': string.ascii_uppercase,
            '?d': string.digits,
            '?s': string.punctuation,
            '?a': string.ascii_letters + string.digits + string.punctuation,
            '?b': string.ascii_letters,
            '?h': '0123456789abcdef',
            '?H': '0123456789ABCDEF',
            '?x': '0123456789abcdefABCDEF',
        }
        
        self.smart_charsets = {
            '?1': string.ascii_lowercase,
            '?2': string.digits,
            '?3': string.ascii_uppercase,
            '?4': string.punctuation,
            '?5': string.ascii_letters + string.digits,
            '?6': string.ascii_lowercase + string.digits,
            '?7': string.ascii_uppercase + string.digits,
            '?8': string.ascii_letters,
            '?9': string.ascii_letters + string.digits + string.punctuation,
        }
        
        self.stats = {
            'total_generated': 0,
            'cache_hits': 0,
            'filtered': 0,
            'start_time': None
        }
        
        self.password_cache = set()
        self.cache_enabled = True
        
        self.filters = []
        
    def parse_mask(self, mask: str) -> List[str]:
        charset_list = []
        i = 0
        
        while i < len(mask):
            if mask[i] == '?' and i + 1 < len(mask):
                char_code = mask[i:i+2]
                if char_code in self.smart_charsets:
                    charset_list.append(self.smart_charsets[char_code])
                    i += 2
                elif char_code in self.charsets:
                    charset_list.append(self.charsets[char_code])
                    i += 2
                else:
                    charset_list.append(mask[i])
                    i += 1
            else:
                charset_list.append(mask[i])
                i += 1
                
        return charset_list
    
    def generate_from_mask(self, mask: str, max_count: Optional[int] = None) -> Iterator[str]:
        charset_list = self.parse_mask(mask)
        count = 0
        
        for combination in itertools.product(*charset_list):
            if max_count and count >= max_count:
                break
                
            password = ''.join(combination)
            
            if self._should_filter(password):
                self.stats['filtered'] += 1
                continue
            
            if self.cache_enabled:
                password_hash = hashlib.md5(password.encode()).hexdigest()
                if password_hash in self.password_cache:
                    self.stats['cache_hits'] += 1
                    continue
                self.password_cache.add(password_hash)
            
            yield password
            count += 1
            self.stats['total_generated'] += 1
    
    def generate_ordered_passwords_list(self, charset: str, min_length: int, max_length: int, target_count: int) -> Union[List[str], Iterator[str]]:
        if target_count > MAX_PASSWORDS_IN_MEMORY or target_count == 0:
            return self.generate_ordered_passwords_generator(charset, min_length, max_length, target_count)
        
        passwords = []
        count = 0
        
        for length in range(min_length, max_length + 1):
            if target_count > 0 and count >= target_count:
                break
            
            for password_tuple in itertools.product(charset, repeat=length):
                if target_count > 0 and count >= target_count:
                    break
                
                password = ''.join(password_tuple)
                
                if len(password) == length and all(c in charset for c in password):
                    if self._should_filter(password):
                        self.stats['filtered'] += 1
                        continue
                    
                    passwords.append(password)
                    count += 1
                    
                    if len(passwords) > MAX_PASSWORDS_IN_MEMORY:
                        return self.generate_ordered_passwords_generator(charset, min_length, max_length, target_count)
        
        return passwords
    
    def generate_ordered_passwords_generator(self, charset: str, min_length: int, max_length: int, target_count: int) -> Iterator[str]:
        count = 0
        
        for length in range(min_length, max_length + 1):
            if target_count > 0 and count >= target_count:
                break
            
            for password_tuple in itertools.product(charset, repeat=length):
                if target_count > 0 and count >= target_count:
                    break
                
                password = ''.join(password_tuple)
                
                if len(password) == length and all(c in charset for c in password):
                    if self._should_filter(password):
                        self.stats['filtered'] += 1
                        continue
                    
                    yield password
                    count += 1
                    self.stats['total_generated'] += 1
    
    def generate_smart_passwords(self, charset: str, min_length: int, max_length: int, 
                                count: int, patterns: Optional[List[str]] = None) -> Iterator[str]:
        generated = 0
        
        if not patterns or 'date' in patterns:
            for date_pwd in self._generate_date_passwords(count // 4 if patterns else count // 3):
                if generated >= count:
                    break
                yield date_pwd
                generated += 1
        
        if not patterns or 'keyboard' in patterns:
            for kb_pwd in self._generate_keyboard_patterns(count // 4 if patterns else count // 3):
                if generated >= count:
                    break
                yield kb_pwd
                generated += 1
        
        if not patterns or 'common' in patterns:
            for common_pwd in self._generate_common_patterns(charset, min_length, max_length, count // 4 if patterns else count // 3):
                if generated >= count:
                    break
                yield common_pwd
                generated += 1
        
        if generated < count:
            for pwd in self.generate_ordered_passwords_generator(charset, min_length, max_length, count - generated):
                yield pwd
                generated += 1
    
    def _generate_date_passwords(self, count: int) -> Iterator[str]:
        import datetime
        
        current_year = datetime.datetime.now().year
        years = [str(y) for y in range(current_year - 10, current_year + 1)]
        months = [f"{m:02d}" for m in range(1, 13)]
        days = [f"{d:02d}" for d in range(1, 32)]
        
        generated = 0
        
        for year in years:
            if generated >= count:
                break
            yield year
            generated += 1
        
        for year in [y[-2:] for y in years]:
            for month in months:
                for day in days[:10]:
                    if generated >= count:
                        return
                    yield year + month + day
                    generated += 1
    
    def _generate_keyboard_patterns(self, count: int) -> Iterator[str]:
        patterns = [
            'qwerty', 'asdfgh', 'zxcvbn', '123456',
            'qwertyui', 'asdfghjk', 'zxcvbnm',
            'qwerty123', 'asdfgh123', 'zxcvbn123',
            '1qaz2wsx', 'qazwsx', 'qwertyuiop',
        ]
        
        generated = 0
        for pattern in patterns:
            if generated >= count:
                break
            yield pattern
            generated += 1
            
            if generated < count:
                yield pattern.capitalize()
                generated += 1
    
    def _generate_common_patterns(self, charset: str, min_length: int, max_length: int, count: int) -> Iterator[str]:
        common = [
            'password', '123456', '12345678', 'qwerty', 'abc123',
            'monkey', '1234567', 'letmein', 'trustno1', 'dragon',
            'baseball', 'iloveyou', 'master', 'sunshine', 'ashley',
        ]
        
        generated = 0
        for base in common:
            if generated >= count:
                break
            
            if min_length <= len(base) <= max_length:
                yield base
                generated += 1
            
            for num in ['123', '1234', '12345']:
                variant = base + num
                if generated >= count:
                    break
                if min_length <= len(variant) <= max_length:
                    yield variant
                    generated += 1
    
    def generate_batch(self, generator_func: Callable, batch_size: int = DEFAULT_BATCH_SIZE) -> Iterator[List[str]]:
        batch = []
        for password in generator_func():
            batch.append(password)
            if len(batch) >= batch_size:
                yield batch
                batch = []
        
        if batch:
            yield batch
    
    def add_filter(self, filter_func: Callable[[str], bool]):
        self.filters.append(filter_func)
    
    def _should_filter(self, password: str) -> bool:
        for filter_func in self.filters:
            if filter_func(password):
                return True
        return False
    
    def get_password_at_index(self, charset: str, min_length: int, max_length: int, index: int) -> str:
        current_index = 0
        
        for length in range(min_length, max_length + 1):
            total_for_length = len(charset) ** length
            if current_index + total_for_length > index:
                relative_index = index - current_index
                password = self._index_to_password(charset, length, relative_index)
                return password
            current_index += total_for_length
        
        max_length_total = sum(len(charset) ** l for l in range(min_length, max_length + 1))
        if index >= max_length_total:
            return self._index_to_password(charset, max_length, max_length_total - 1)
        
        return ""
    
    def _index_to_password(self, charset: str, length: int, index: int) -> str:
        password = []
        remaining_index = index
        
        for i in range(length):
            charset_size = len(charset)
            char_index = remaining_index % charset_size
            password.append(charset[char_index])
            remaining_index //= charset_size
        
        return ''.join(reversed(password))
    
    def calculate_total_combinations(self, charset: str, min_length: int, max_length: int) -> int:
        total = 0
        charset_size = len(charset)
        
        for length in range(min_length, max_length + 1):
            total += charset_size ** length
        
        return total
    
    def calculate_mask_combinations(self, mask: str) -> int:
        charset_list = self.parse_mask(mask)
        total = 1
        
        for charset in charset_list:
            if isinstance(charset, str):
                total *= len(charset)
            else:
                total *= 1
        
        return total
    
    def get_progress_info(self, charset: str, min_length: int, max_length: int, current_index: int) -> Dict[str, Any]:
        total_combinations = self.calculate_total_combinations(charset, min_length, max_length)
        
        current_length = min_length
        accumulated = 0
        
        for length in range(min_length, max_length + 1):
            length_combinations = len(charset) ** length
            if accumulated + length_combinations > current_index:
                current_length = length
                break
            accumulated += length_combinations
        
        length_start_index = sum(len(charset) ** l for l in range(min_length, current_length))
        length_progress = current_index - length_start_index if current_index >= length_start_index else 0
        length_total = len(charset) ** current_length if current_length <= max_length else 0
        
        return {
            'total_combinations': total_combinations,
            'current_index': current_index,
            'progress_percent': (current_index / total_combinations * 100) if total_combinations > 0 else 0,
            'current_length': current_length,
            'length_progress': length_progress,
            'length_total': length_total,
            'length_progress_percent': (length_progress / length_total * 100) if length_total > 0 else 0,
            'stats': self.stats.copy()
        }
    
    def reset_stats(self):
        self.stats = {
            'total_generated': 0,
            'cache_hits': 0,
            'filtered': 0,
            'start_time': time.time()
        }
        self.password_cache.clear()


class OrderedPasswordGenerator(AdvancedPasswordGenerator):
    pass
