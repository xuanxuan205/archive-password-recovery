import json
import os
import sys
import time
import re
import shutil
from typing import Dict, Optional, Any
from datetime import datetime

def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

BASE_PATH = get_base_path()
PROGRESS_DIR = os.path.join(BASE_PATH, "crack_progress")
STATS_DIR = os.path.join(BASE_PATH, "crack_stats")

def ensure_directories():
    try:
        os.makedirs(PROGRESS_DIR, exist_ok=True)
        os.makedirs(STATS_DIR, exist_ok=True)
        test_file = os.path.join(PROGRESS_DIR, ".test_write")
        try:
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
        except:
            pass
    except Exception as e:
        print(f"创建目录失败: {e}")
        raise

def sanitize_filename(filename: str) -> str:
    if not filename:
        return "unknown_file"
    
    invalid_chars = r'[<>:"/\\|?*]'
    sanitized = re.sub(invalid_chars, '_', filename)
    
    sanitized = sanitized.strip(' .')
    
    if len(sanitized) > 200:
        name, ext = os.path.splitext(sanitized)
        sanitized = name[:200-len(ext)] + ext
    
    if not sanitized or sanitized == '.':
        sanitized = "unknown_file"
    
    return sanitized

def save_progress(file_path: str, progress_data: Dict, auto_save: bool = False):
    try:
        if not file_path:
            return False, "文件路径为空"
        
        if not isinstance(progress_data, dict):
            return False, "进度数据格式错误"
        
        try:
            ensure_directories()
        except Exception as e:
            return False, f"无法创建进度目录: {str(e)}"
        
        file_name = os.path.basename(file_path)
        if not file_name:
            file_name = "unknown_file"
        
        sanitized_name = sanitize_filename(file_name)
        
        enhanced_data = {
            'file_path': file_path,
            'file_name': file_name,
            'timestamp': datetime.now().isoformat(),
            'progress_data': progress_data,
            'version': '1.0.8',
            'auto_save': auto_save
        }
        
        if progress_data:
            enhanced_data.update({
                'current_mode': progress_data.get('mode', 'unknown'),
                'current_position': progress_data.get('current_position', 0),
                'total_combinations': progress_data.get('total_combinations', 0),
                'started_at': progress_data.get('started_at', datetime.now().isoformat()),
                'last_updated': datetime.now().isoformat(),
                'charset': progress_data.get('charset', ''),
                'min_length': progress_data.get('min_length', 1),
                'max_length': progress_data.get('max_length', 11),
                'mask': progress_data.get('mask', ''),
                'wordlist': progress_data.get('wordlist', '')
            })
        
        progress_file = os.path.join(PROGRESS_DIR, f"{sanitized_name}.progress.json")
        
        temp_file = progress_file + ".tmp"
        try:
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(enhanced_data, f, indent=4, ensure_ascii=False)
            
            if os.path.exists(progress_file):
                try:
                    os.remove(progress_file)
                except:
                    backup_file = progress_file + ".bak"
                    try:
                        if os.path.exists(backup_file):
                            os.remove(backup_file)
                        os.rename(progress_file, backup_file)
                    except:
                        pass
            
            shutil.move(temp_file, progress_file)
            
        except PermissionError:
            return False, f"文件被占用或无写入权限: {progress_file}"
        except OSError as e:
            return False, f"文件系统错误: {str(e)}"
        except Exception as e:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            except:
                pass
            return False, f"保存文件时发生错误: {str(e)}"
        
        return True, ""
        
    except Exception as e:
        error_msg = f"保存进度失败: {str(e)}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        return False, error_msg

def load_progress(file_path: str) -> Optional[Dict]:
    try:
        if not file_path:
            return None
        
        ensure_directories()
        
        file_name = os.path.basename(file_path)
        if not file_name:
            return None
        
        sanitized_name = sanitize_filename(file_name)
        progress_file = os.path.join(PROGRESS_DIR, f"{sanitized_name}.progress.json")
        
        if not os.path.exists(progress_file):
            return None
        
        try:
            with open(progress_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError:
            backup_file = progress_file + ".bak"
            if os.path.exists(backup_file):
                try:
                    with open(backup_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                except:
                    return None
            else:
                return None
        
        version = data.get('version', '1.0.4')
        if version < '1.0.8':
            if 'progress_data' in data:
                return data['progress_data']
            return data
        
        return data.get('progress_data', data)
    except Exception as e:
        print(f"加载进度失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def delete_progress(file_path: str) -> bool:
    try:
        if not file_path:
            return False
        
        ensure_directories()
        
        file_name = os.path.basename(file_path)
        if not file_name:
            return False
        
        sanitized_name = sanitize_filename(file_name)
        progress_file = os.path.join(PROGRESS_DIR, f"{sanitized_name}.progress.json")
        
        if os.path.exists(progress_file):
            try:
                os.remove(progress_file)
            except:
                pass
        
        backup_file = progress_file + ".bak"
        if os.path.exists(backup_file):
            try:
                os.remove(backup_file)
            except:
                pass
        
        return True
    except Exception as e:
        print(f"删除进度失败: {e}")
        return False

def list_all_progress() -> list:
    try:
        ensure_directories()
        progress_files = []
        for filename in os.listdir(PROGRESS_DIR):
            if filename.endswith('.progress.json'):
                file_path = os.path.join(PROGRESS_DIR, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        progress_files.append({
                            'filename': filename,
                            'file_path': data.get('file_path', ''),
                            'file_name': data.get('file_name', filename),
                            'timestamp': data.get('timestamp', ''),
                            'mode': data.get('current_mode', 'unknown'),
                            'progress': data.get('current_position', 0)
                        })
                except:
                    pass
        return sorted(progress_files, key=lambda x: x.get('timestamp', ''), reverse=True)
    except Exception as e:
        print(f"列出进度文件失败: {e}")
        return []

def save_crack_statistics(file_path: str, result: Dict) -> bool:
    try:
        ensure_directories()
        
        stats_file = os.path.join(STATS_DIR, "crack_statistics.json")
        
        stats = {}
        if os.path.exists(stats_file):
            try:
                with open(stats_file, 'r', encoding='utf-8') as f:
                    stats = json.load(f)
            except:
                stats = {}
        
        if 'total_cracks' not in stats:
            stats['total_cracks'] = 0
            stats['successful_cracks'] = 0
            stats['failed_cracks'] = 0
            stats['total_time'] = 0
            stats['total_attempts'] = 0
            stats['crack_history'] = []
        
        stats['total_cracks'] += 1
        
        crack_record = {
            'file_path': file_path,
            'file_name': os.path.basename(file_path),
            'timestamp': datetime.now().isoformat(),
            'success': result.get('success', False),
            'password': result.get('password', ''),
            'time_taken': result.get('time_taken', 0),
            'attempts': result.get('attempts', 0),
            'mode': result.get('mode', 'unknown')
        }
        
        if result.get('success', False):
            stats['successful_cracks'] += 1
        else:
            stats['failed_cracks'] += 1
        
        stats['total_time'] += result.get('time_taken', 0)
        stats['total_attempts'] += result.get('attempts', 0)
        stats['crack_history'].append(crack_record)
        
        if len(stats['crack_history']) > 100:
            stats['crack_history'] = stats['crack_history'][-100:]
        
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=4, ensure_ascii=False)
        
        return True
    except Exception as e:
        print(f"保存统计信息失败: {e}")
        return False

def load_crack_statistics() -> Dict:
    try:
        ensure_directories()
        stats_file = os.path.join(STATS_DIR, "crack_statistics.json")
        
        if not os.path.exists(stats_file):
            return {
                'total_cracks': 0,
                'successful_cracks': 0,
                'failed_cracks': 0,
                'total_time': 0,
                'total_attempts': 0,
                'success_rate': 0,
                'success_probability': 0,
                'average_time': 0,
                'average_attempts': 0,
                'crack_history': []
            }
        
        with open(stats_file, 'r', encoding='utf-8') as f:
            stats = json.load(f)
        
        total = stats.get('total_cracks', 0)
        if total > 0:
            stats['success_rate'] = round(stats.get('successful_cracks', 0) / total * 100, 2)
            stats['average_time'] = round(stats.get('total_time', 0) / total, 2)
            stats['average_attempts'] = round(stats.get('total_attempts', 0) / total, 2)
            
            avg_time = stats['average_time']
            avg_attempts = stats['average_attempts']
            
            attempts_factor = 1.0 / (1.0 + avg_attempts / 10000.0)
            time_factor = 1.0 / (1.0 + avg_time / 100.0)
            
            success_probability = (attempts_factor * 0.5 + time_factor * 0.5) * 100
            
            success_probability = max(10.0, min(95.0, success_probability))
            stats['success_probability'] = round(success_probability, 2)
        else:
            stats['success_rate'] = 0
            stats['average_time'] = 0
            stats['average_attempts'] = 0
            stats['success_probability'] = 0
        
        return stats
    except Exception as e:
        print(f"加载统计信息失败: {e}")
        return {}

def clear_statistics() -> bool:
    try:
        ensure_directories()
        stats_file = os.path.join(STATS_DIR, "crack_statistics.json")
        if os.path.exists(stats_file):
            os.remove(stats_file)
        return True
    except Exception as e:
        print(f"清空统计信息失败: {e}")
        return False