
import queue
import threading
from dataclasses import dataclass
from typing import Optional

@dataclass
class PasswordAttempt:
    attempt_number: int
    password: str
    timestamp: float
    duration_ms: float
    success: bool
    method: str
    source: str
    charset: str = ""
    length: int = 0

@dataclass
class CrackPhase:
    phase_name: str
    method: str
    start_time: float
    end_time: float = 0
    total_attempts: int = 0
    successful_attempts: int = 0
    avg_speed: float = 0
    charset_used: str = ""
    length_range: str = ""

@dataclass
class CrackStats:
    total_attempts: int
    success_count: int
    avg_speed: float
    duration: float
    found_password: Optional[str]
    found_attempt_number: int

class DataQueue:
    def __init__(self, maxsize: int = 5000):
        self._attempt_queue = queue.Queue(maxsize=maxsize)
        self._stats_queue = queue.Queue(maxsize=100)
        self._lock = threading.Lock()
        self._is_running = True
        
        self._total_attempts = 0
        self._success_count = 0
        self._found_password = None
        self._found_attempt_number = 0
        self._start_time = 0
        self._last_attempt_time = 0
    
    def start_crack(self):
        import time
        with self._lock:
            self._start_time = time.time()
            self._total_attempts = 0
            self._success_count = 0
            self._found_password = None
            self._found_attempt_number = 0
            self._last_attempt_time = 0
            
            while not self._attempt_queue.empty():
                try:
                    self._attempt_queue.get_nowait()
                except queue.Empty:
                    break
            while not self._stats_queue.empty():
                try:
                    self._stats_queue.get_nowait()
                except queue.Empty:
                    break
    
    def put_attempt(self, attempt: PasswordAttempt):
        import time
        if not self._is_running:
            return
        
        with self._lock:
            self._total_attempts += 1
            self._last_attempt_time = time.time()
            if attempt.success:
                self._success_count += 1
                self._found_password = attempt.password
                self._found_attempt_number = attempt.attempt_number
        
        try:
            self._attempt_queue.put_nowait(attempt)
        except queue.Full:
            try:
                self._attempt_queue.get_nowait()
                self._attempt_queue.put_nowait(attempt)
            except queue.Empty:
                pass
        
        self._update_stats()
    
    def _update_stats(self):
        import time
        
        with self._lock:
            if self._start_time == 0:
                self._start_time = time.time()
            
            current_time = time.time()
            duration = current_time - self._start_time
            avg_speed = self._total_attempts / duration if duration > 0 else 0
            
            stats = CrackStats(
                total_attempts=self._total_attempts,
                success_count=self._success_count,
                avg_speed=avg_speed,
                duration=duration,
                found_password=self._found_password,
                found_attempt_number=self._found_attempt_number
            )
        
        try:
            self._stats_queue.put_nowait(stats)
        except queue.Full:
            try:
                self._stats_queue.get_nowait()
                self._stats_queue.put_nowait(stats)
            except queue.Empty:
                pass
    
    def get_attempts(self, count: int = 100) -> list:
        attempts = []
        for _ in range(count):
            try:
                attempt = self._attempt_queue.get_nowait()
                attempts.append(attempt)
            except queue.Empty:
                break
        return attempts
    
    def get_stats(self) -> Optional[CrackStats]:
        try:
            while not self._stats_queue.empty():
                stats = self._stats_queue.get_nowait()
            return stats
        except queue.Empty:
            return None
    
    def has_attempts(self) -> bool:
        return not self._attempt_queue.empty()
    
    def close(self):
        self._is_running = False

_global_queue = DataQueue()

def get_global_queue() -> DataQueue:
    return _global_queue