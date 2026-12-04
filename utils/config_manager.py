import json
import os
from typing import Dict, Any, Optional

CONFIG_DIR = "config"
CONFIG_FILE = os.path.join(CONFIG_DIR, "user_settings.json")

DEFAULT_CONFIG = {
    'version': '1.1.0',
    'ui': {
        'language': 'zh',
        'window_width': 1400,
        'window_height': 1050,
        'theme': 'modern',
        'auto_save_logs': True,
        'log_retention_days': 30
    },
    'crack': {
        'default_mode': 'brute',
        'default_min_length': 1,
        'default_max_length': 11,
        'default_charset': 'all',
        'auto_save_progress': True,
        'auto_save_interval': 300,
        'max_concurrent_files': 3
    },
    'advanced': {
        'enable_gpu': True,
        'enable_hashcat': True,
        'enable_john': True,
        'thread_count': 4,
        'batch_size': 1000
    },
    'paths': {
        'default_dict_dir': 'dictionaries',
        'default_export_dir': 'crack_results',
        'last_file_path': ''
    },
    'statistics': {
        'enable_stats': True,
        'auto_save_stats': True
    },
    'personalization': {
        'homepage_slogan_zh': '长风破浪会有时，直挂云帆济沧海',
        'homepage_slogan_en': 'A time will come to ride the wind and cleave the waves; I\'ll set my cloud-like sail to cross the sea which raves.',
        'about_author': 'DeZai',
        'about_qq': ''
    }
}

def ensure_config_dir():
    os.makedirs(CONFIG_DIR, exist_ok=True)

def load_config() -> Dict[str, Any]:
    try:
        ensure_config_dir()
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
            merged_config = DEFAULT_CONFIG.copy()
            merged_config.update(config)
            for key in ['ui', 'crack', 'advanced', 'paths', 'statistics', 'personalization']:
                if key in config:
                    merged_config[key] = {**DEFAULT_CONFIG.get(key, {}), **config[key]}
            return merged_config
        else:
            return DEFAULT_CONFIG.copy()
    except Exception as e:
        print(f"加载配置失败: {e}")
        return DEFAULT_CONFIG.copy()

def save_config(config: Dict[str, Any]) -> bool:
    try:
        ensure_config_dir()
        config['version'] = '1.1.0'
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"保存配置失败: {e}")
        return False

def get_config_value(key_path: str, default: Any = None) -> Any:
    config = load_config()
    keys = key_path.split('.')
    value = config
    for key in keys:
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return default
    return value

def set_config_value(key_path: str, value: Any) -> bool:
    config = load_config()
    keys = key_path.split('.')
    current = config
    
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    
    current[keys[-1]] = value
    
    return save_config(config)

def reset_config() -> bool:
    try:
        if os.path.exists(CONFIG_FILE):
            os.remove(CONFIG_FILE)
        return True
    except Exception as e:
        print(f"重置配置失败: {e}")
        return False
