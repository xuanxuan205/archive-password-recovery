
import time
import threading
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass
from .data_queue import get_global_queue, PasswordAttempt as QueueAttempt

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

class PreviewManager:
    def __init__(self):
        self.attempts: List[PasswordAttempt] = []
        self.phases: List[CrackPhase] = []
        self.current_phase: Optional[CrackPhase] = None
        self.lock = threading.Lock()
        self.max_attempts_to_store = 10000
        self.preview_callbacks: List[Callable[[PasswordAttempt], None]] = []
        self.phase_callbacks: List[Callable[[CrackPhase], None]] = []
        self.start_time: float = 0
        self.last_attempt_time: float = 0
        self.found_password: Optional[str] = None
        self.found_attempt_number: int = 0
        self._data_queue = get_global_queue()
    
    def start_crack(self):
        with self.lock:
            self.start_time = time.time()
            self._data_queue._start_time = self.start_time
            self.attempts = []
            self.phases = []
            self.current_phase = None
            self.found_password = None
            self.found_attempt_number = 0
            self._data_queue.start_crack()
    
    def start_phase(self, phase_name: str, method: str, charset_used: str = "", length_range: str = ""):
        with self.lock:
            if self.current_phase:
                self.end_phase()
            
            self.current_phase = CrackPhase(
                phase_name=phase_name,
                method=method,
                start_time=time.time(),
                charset_used=charset_used,
                length_range=length_range
            )
            self.phases.append(self.current_phase)
        
        for callback in self.phase_callbacks:
            try:
                callback(self.current_phase)
            except:
                pass
    
    def end_phase(self):
        with self.lock:
            if self.current_phase:
                self.current_phase.end_time = time.time()
                duration = self.current_phase.end_time - self.current_phase.start_time
                if duration > 0:
                    self.current_phase.avg_speed = self.current_phase.total_attempts / duration
        
        for callback in self.phase_callbacks:
            try:
                callback(self.current_phase)
            except:
                pass
    
    def record_attempt(self, password: str, method: str, source: str, charset: str = "", success: bool = False):
        current_time = time.time()
        duration_ms = (current_time - self.last_attempt_time) * 1000 if self.last_attempt_time else 0
        self.last_attempt_time = current_time
        self._data_queue._last_attempt_time = current_time
        
        attempt = PasswordAttempt(
            attempt_number=len(self.attempts) + 1,
            password=password,
            timestamp=current_time,
            duration_ms=duration_ms,
            success=success,
            method=method,
            source=source,
            charset=charset,
            length=len(password)
        )
        
        queue_attempt = QueueAttempt(
            attempt_number=attempt.attempt_number,
            password=attempt.password,
            timestamp=attempt.timestamp,
            duration_ms=attempt.duration_ms,
            success=attempt.success,
            method=attempt.method,
            source=attempt.source,
            charset=attempt.charset,
            length=attempt.length
        )
        self._data_queue.put_attempt(queue_attempt)
        
        with self.lock:
            self.attempts.append(attempt)
            
            if len(self.attempts) > self.max_attempts_to_store:
                self.attempts = self.attempts[-self.max_attempts_to_store:]
            
            if self.current_phase:
                self.current_phase.total_attempts += 1
                if success:
                    self.current_phase.successful_attempts += 1
            
            if success:
                self.found_password = password
                self.found_attempt_number = attempt.attempt_number
        
        for callback in self.preview_callbacks:
            try:
                callback(attempt)
            except:
                pass
    
    def add_preview_callback(self, callback: Callable[[PasswordAttempt], None]):
        self.preview_callbacks.append(callback)
    
    def remove_preview_callback(self, callback: Callable[[PasswordAttempt], None]):
        if callback in self.preview_callbacks:
            self.preview_callbacks.remove(callback)
    
    def add_phase_callback(self, callback: Callable[[CrackPhase], None]):
        self.phase_callbacks.append(callback)
    
    def remove_phase_callback(self, callback: Callable[[CrackPhase], None]):
        if callback in self.phase_callbacks:
            self.phase_callbacks.remove(callback)
    
    def get_recent_attempts(self, count: int = 50) -> List[PasswordAttempt]:
        with self.lock:
            return list(self.attempts[-count:])
    
    def get_all_attempts(self) -> List[PasswordAttempt]:
        with self.lock:
            return list(self.attempts)
    
    def get_phases(self) -> List[CrackPhase]:
        with self.lock:
            return list(self.phases)
    
    def get_statistics(self) -> Dict:
        with self.lock:
            total_attempts = len(self.attempts)
            duration = time.time() - self.start_time if self.start_time else 0
            avg_speed = total_attempts / duration if duration > 0 else 0
            
            success_count = sum(1 for a in self.attempts if a.success)
            
            methods = {}
            sources = {}
            for attempt in self.attempts:
                methods[attempt.method] = methods.get(attempt.method, 0) + 1
                sources[attempt.source] = sources.get(attempt.source, 0) + 1
            
            return {
                'total_attempts': total_attempts,
                'success_count': success_count,
                'duration': duration,
                'avg_speed': avg_speed,
                'found_password': self.found_password,
                'found_attempt_number': self.found_attempt_number,
                'methods': methods,
                'sources': sources,
                'phases': len(self.phases)
            }
    
    def get_attempt_by_index(self, index: int) -> Optional[PasswordAttempt]:
        with self.lock:
            if 0 <= index < len(self.attempts):
                return self.attempts[index]
            return None
    
    def clear(self):
        with self.lock:
            self.attempts = []
            self.phases = []
            self.current_phase = None
            self.start_time = 0
            self.last_attempt_time = 0
            self.found_password = None
            self.found_attempt_number = 0
            self._data_queue.start_crack()