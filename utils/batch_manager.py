import os
import json
import time
from typing import List, Dict, Optional, Callable
from datetime import datetime
from queue import Queue
import threading

BATCH_QUEUE_FILE = "batch_queue.json"

class BatchFileManager:
    
    def __init__(self):
        self.queue: List[Dict] = []
        self.current_index = 0
        self.results: List[Dict] = []
        self.load_queue()
    
    def add_file(self, file_path: str, mode: str = 'brute', **kwargs) -> bool:
        if not os.path.exists(file_path):
            return False
        
        file_info = {
            'file_path': file_path,
            'file_name': os.path.basename(file_path),
            'mode': mode,
            'params': kwargs,
            'added_at': datetime.now().isoformat(),
            'status': 'pending',
            'result': None
        }
        
        for item in self.queue:
            if item.get('file_path') == file_path and item.get('status') == 'pending':
                return False
        
        self.queue.append(file_info)
        self.save_queue()
        return True
    
    def remove_file(self, index: int) -> bool:
        if 0 <= index < len(self.queue):
            self.queue.pop(index)
            if self.current_index >= len(self.queue):
                self.current_index = max(0, len(self.queue) - 1)
            self.save_queue()
            return True
        return False
    
    def clear_queue(self) -> bool:
        self.queue = []
        self.current_index = 0
        self.save_queue()
        return True
    
    def get_queue(self) -> List[Dict]:
        return self.queue.copy()
    
    def get_current_file(self) -> Optional[Dict]:
        if 0 <= self.current_index < len(self.queue):
            return self.queue[self.current_index]
        return None
    
    def mark_complete(self, result: Dict) -> bool:
        if 0 <= self.current_index < len(self.queue):
            self.queue[self.current_index]['status'] = 'completed'
            self.queue[self.current_index]['result'] = result
            self.queue[self.current_index]['completed_at'] = datetime.now().isoformat()
            self.results.append(self.queue[self.current_index].copy())
            self.current_index += 1
            self.save_queue()
            return True
        return False
    
    def mark_failed(self, error: str) -> bool:
        if 0 <= self.current_index < len(self.queue):
            self.queue[self.current_index]['status'] = 'failed'
            self.queue[self.current_index]['error'] = error
            self.queue[self.current_index]['completed_at'] = datetime.now().isoformat()
            self.current_index += 1
            self.save_queue()
            return True
        return False
    
    def mark_processing(self) -> bool:
        if 0 <= self.current_index < len(self.queue):
            self.queue[self.current_index]['status'] = 'processing'
            self.queue[self.current_index]['started_at'] = datetime.now().isoformat()
            self.save_queue()
            return True
        return False
    
    def has_next(self) -> bool:
        return self.current_index < len(self.queue)
    
    def get_progress(self) -> Dict:
        total = len(self.queue)
        if total == 0:
            return {
                'total': 0,
                'completed': 0,
                'failed': 0,
                'pending': 0,
                'processing': 0,
                'progress_percent': 0
            }
        
        completed = sum(1 for item in self.queue if item.get('status') == 'completed')
        failed = sum(1 for item in self.queue if item.get('status') == 'failed')
        processing = sum(1 for item in self.queue if item.get('status') == 'processing')
        pending = total - completed - failed - processing
        
        return {
            'total': total,
            'completed': completed,
            'failed': failed,
            'pending': pending,
            'processing': processing,
            'current_index': self.current_index,
            'progress_percent': round((completed + failed) / total * 100, 2) if total > 0 else 0
        }
    
    def save_queue(self) -> bool:
        try:
            data = {
                'queue': self.queue,
                'current_index': self.current_index,
                'saved_at': datetime.now().isoformat()
            }
            with open(BATCH_QUEUE_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存队列失败: {e}")
            return False
    
    def load_queue(self) -> bool:
        try:
            if os.path.exists(BATCH_QUEUE_FILE):
                with open(BATCH_QUEUE_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.queue = data.get('queue', [])
                    self.current_index = data.get('current_index', 0)
                    
                    for item in self.queue:
                        if item.get('status') == 'processing':
                            item['status'] = 'pending'
                    
                    return True
        except Exception as e:
            print(f"加载队列失败: {e}")
        return False
    
    def export_results(self, output_file: str) -> bool:
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'exported_at': datetime.now().isoformat(),
                    'total_files': len(self.queue),
                    'results': self.results,
                    'queue': self.queue
                }, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"导出结果失败: {e}")
            return False
