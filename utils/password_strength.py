class PasswordStrengthCalculator:
    
    GPU_PERFORMANCE_DB = {
        'RTX 4090': {'cuda_cores': 16384, 'base_clock': 2.23, 'estimated_pwd_per_sec': 5000000, 'memory_gb': 24},
        'RTX 4080': {'cuda_cores': 10240, 'base_clock': 2.21, 'estimated_pwd_per_sec': 3200000, 'memory_gb': 16},
        'RTX 4070 Ti': {'cuda_cores': 7168, 'base_clock': 2.31, 'estimated_pwd_per_sec': 2200000, 'memory_gb': 12},
        'RTX 4070': {'cuda_cores': 5888, 'base_clock': 2.21, 'estimated_pwd_per_sec': 1800000, 'memory_gb': 12},
        'RTX 4060 Ti': {'cuda_cores': 4352, 'base_clock': 2.31, 'estimated_pwd_per_sec': 1300000, 'memory_gb': 8},
        'RTX 4060': {'cuda_cores': 3072, 'base_clock': 2.23, 'estimated_pwd_per_sec': 950000, 'memory_gb': 8},
        
        'RTX 3090': {'cuda_cores': 10496, 'base_clock': 1.39, 'estimated_pwd_per_sec': 2800000, 'memory_gb': 24},
        'RTX 3080 Ti': {'cuda_cores': 10240, 'base_clock': 1.36, 'estimated_pwd_per_sec': 2600000, 'memory_gb': 12},
        'RTX 3080': {'cuda_cores': 8704, 'base_clock': 1.44, 'estimated_pwd_per_sec': 2200000, 'memory_gb': 10},
        'RTX 3070 Ti': {'cuda_cores': 6144, 'base_clock': 1.57, 'estimated_pwd_per_sec': 1600000, 'memory_gb': 8},
        'RTX 3070': {'cuda_cores': 5888, 'base_clock': 1.50, 'estimated_pwd_per_sec': 1500000, 'memory_gb': 8},
        'RTX 3060 Ti': {'cuda_cores': 4864, 'base_clock': 1.41, 'estimated_pwd_per_sec': 1200000, 'memory_gb': 8},
        'RTX 3060': {'cuda_cores': 3584, 'base_clock': 1.32, 'estimated_pwd_per_sec': 900000, 'memory_gb': 12},
        
        'RTX 2080 Ti': {'cuda_cores': 4352, 'base_clock': 1.35, 'estimated_pwd_per_sec': 1100000, 'memory_gb': 11},
        'RTX 2080': {'cuda_cores': 2944, 'base_clock': 1.51, 'estimated_pwd_per_sec': 750000, 'memory_gb': 8},
        'RTX 2070': {'cuda_cores': 2304, 'base_clock': 1.41, 'estimated_pwd_per_sec': 600000, 'memory_gb': 8},
        'RTX 2060': {'cuda_cores': 1920, 'base_clock': 1.36, 'estimated_pwd_per_sec': 500000, 'memory_gb': 6},
        
        'GTX 1080 Ti': {'cuda_cores': 3584, 'base_clock': 1.48, 'estimated_pwd_per_sec': 900000, 'memory_gb': 11},
        'GTX 1080': {'cuda_cores': 2560, 'base_clock': 1.60, 'estimated_pwd_per_sec': 650000, 'memory_gb': 8},
        'GTX 1070': {'cuda_cores': 1920, 'base_clock': 1.50, 'estimated_pwd_per_sec': 500000, 'memory_gb': 8},
        'GTX 1060': {'cuda_cores': 1280, 'base_clock': 1.50, 'estimated_pwd_per_sec': 320000, 'memory_gb': 6},
        
        'RX 7900 XTX': {'cuda_cores': 6144, 'base_clock': 2.30, 'estimated_pwd_per_sec': 1800000, 'memory_gb': 24},
        'RX 7900 XT': {'cuda_cores': 5376, 'base_clock': 2.00, 'estimated_pwd_per_sec': 1500000, 'memory_gb': 20},
        'RX 6900 XT': {'cuda_cores': 5120, 'base_clock': 1.82, 'estimated_pwd_per_sec': 1300000, 'memory_gb': 16},
        'RX 6800 XT': {'cuda_cores': 3840, 'base_clock': 2.01, 'estimated_pwd_per_sec': 1000000, 'memory_gb': 16},
        
        'Intel Arc A770': {'cuda_cores': 384, 'base_clock': 2.10, 'estimated_pwd_per_sec': 400000, 'memory_gb': 16},
        'Intel Arc A750': {'cuda_cores': 288, 'base_clock': 2.00, 'estimated_pwd_per_sec': 300000, 'memory_gb': 8},
    }
    
    CHARSETS = {
        '数字': {'size': 10, 'chars': '0123456789', 'description': '0-9'},
        '小写字母': {'size': 26, 'chars': 'abcdefghijklmnopqrstuvwxyz', 'description': 'a-z'},
        '大写字母': {'size': 26, 'chars': 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'description': 'A-Z'},
        '小写字母+数字': {'size': 36, 'chars': 'abcdefghijklmnopqrstuvwxyz0123456789', 'description': 'a-z, 0-9'},
        '大小写字母': {'size': 52, 'chars': 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', 'description': 'a-z, A-Z'},
        '大小写字母+数字': {'size': 62, 'chars': 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', 'description': 'a-z, A-Z, 0-9'},
        '常用符号': {'size': 32, 'chars': '!@#$%^&*()_+-=[]{}|;:,.<>?', 'description': '常用符号'},
        '小写字母+数字+符号': {'size': 68, 'chars': 'abcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*()_+-=', 'description': 'a-z, 0-9, 常用符号'},
        '全字符集': {'size': 94, 'chars': 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()_+-=[]{}|;:,.<>?', 'description': '所有可打印字符'},
    }
    
    @staticmethod
    def estimate_gpu_performance(gpu_name):
        if not gpu_name:
            return {'pwd_per_sec': 500000, 'name': '未知GPU', 'memory_gb': 0}
        
        gpu_name_upper = gpu_name.upper()
        
        for model, specs in PasswordStrengthCalculator.GPU_PERFORMANCE_DB.items():
            if model.upper() in gpu_name_upper:
                return {
                    'pwd_per_sec': specs['estimated_pwd_per_sec'],
                    'name': model,
                    'memory_gb': specs['memory_gb'],
                    'cuda_cores': specs['cuda_cores'],
                    'base_clock': specs['base_clock']
                }
        
        if 'RTX' in gpu_name_upper:
            if '40' in gpu_name_upper:
                return {'pwd_per_sec': 1500000, 'name': gpu_name, 'memory_gb': 8}
            elif '30' in gpu_name_upper:
                return {'pwd_per_sec': 1000000, 'name': gpu_name, 'memory_gb': 8}
            elif '20' in gpu_name_upper:
                return {'pwd_per_sec': 600000, 'name': gpu_name, 'memory_gb': 8}
        
        if 'GTX' in gpu_name_upper:
            return {'pwd_per_sec': 500000, 'name': gpu_name, 'memory_gb': 6}
        
        if 'RX' in gpu_name_upper:
            if '7900' in gpu_name_upper:
                return {'pwd_per_sec': 1500000, 'name': gpu_name, 'memory_gb': 20}
            elif '6900' in gpu_name_upper:
                return {'pwd_per_sec': 1200000, 'name': gpu_name, 'memory_gb': 16}
            else:
                return {'pwd_per_sec': 800000, 'name': gpu_name, 'memory_gb': 8}
        
        if 'Arc' in gpu_name_upper:
            return {'pwd_per_sec': 350000, 'name': gpu_name, 'memory_gb': 8}
        
        return {'pwd_per_sec': 500000, 'name': gpu_name, 'memory_gb': 0}
    
    @staticmethod
    def calculate_combinations(min_length, max_length, charset_size):
        total = 0
        for length in range(min_length, max_length + 1):
            total += charset_size ** length
        return total
    
    @staticmethod
    def format_time(seconds):
        if seconds <= 0:
            return "瞬间"
        
        if seconds < 0.001:
            return f"{int(seconds * 1000000)} 微秒"
        elif seconds < 1:
            return f"{int(seconds * 1000)} 毫秒"
        elif seconds < 60:
            return f"{seconds:.1f} 秒"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.1f} 分钟"
        elif seconds < 86400:
            hours = seconds / 3600
            return f"{hours:.1f} 小时"
        elif seconds < 31536000:
            days = seconds / 86400
            if days < 365:
                return f"{days:.1f} 天"
            else:
                years = days / 365
                return f"{years:.1f} 年"
        else:
            years = seconds / 31536000
            if years < 1000:
                return f"{years:.1f} 年"
            elif years < 1000000:
                return f"{years / 1000:.1f} 千年"
            else:
                return f"{years / 1000000:.1f} 百万年"
    
    @staticmethod
    def get_strength_level(total_combinations, gpu_pwd_per_sec):
        seconds = total_combinations / gpu_pwd_per_sec
        
        if seconds < 1:
            return {"level": 1, "label": "🔴 极低", "description": "瞬间可破解", "risk": "极危险"}
        elif seconds < 60:
            return {"level": 2, "label": "🟠 低", "description": "1分钟内可破解", "risk": "危险"}
        elif seconds < 3600:
            return {"level": 3, "label": "🟡 中等", "description": "1小时内可破解", "risk": "较危险"}
        elif seconds < 86400:
            return {"level": 4, "label": "🟢 较高", "description": "1天内可破解", "risk": "中等"}
        elif seconds < 31536000:
            return {"level": 5, "label": "🔵 高", "description": "1年内可破解", "risk": "较安全"}
        elif seconds < 31536000 * 100:
            return {"level": 6, "label": "🟣 非常高", "description": "100年内可破解", "risk": "安全"}
        elif seconds < 31536000 * 10000:
            return {"level": 7, "label": "⚫️ 极高", "description": "1万年内可破解", "risk": "非常安全"}
        else:
            return {"level": 8, "label": "✨ 无敌", "description": "几乎不可能破解", "risk": "绝对安全"}
    
    @staticmethod
    def calculate(min_length, max_length, charset_name, gpu_name=None, gpu_available=True):
        charset_info = PasswordStrengthCalculator.CHARSETS.get(charset_name, {'size': 94})
        charset_size = charset_info['size']
        
        if min_length <= 0 or max_length < min_length:
            return {
                'valid': False,
                'error': '无效的密码长度参数'
            }
        
        total_combinations = PasswordStrengthCalculator.calculate_combinations(min_length, max_length, charset_size)
        
        if gpu_available and gpu_name:
            gpu_specs = PasswordStrengthCalculator.estimate_gpu_performance(gpu_name)
            gpu_pwd_per_sec = gpu_specs['pwd_per_sec']
            cpu_pwd_per_sec = 10000
        else:
            gpu_pwd_per_sec = 500000
            cpu_pwd_per_sec = 10000
            gpu_specs = {'name': '默认GPU', 'memory_gb': 0}
        
        avg_seconds_gpu = total_combinations / gpu_pwd_per_sec / 2
        max_seconds_gpu = total_combinations / gpu_pwd_per_sec
        
        avg_seconds_cpu = total_combinations / cpu_pwd_per_sec / 2
        max_seconds_cpu = total_combinations / cpu_pwd_per_sec
        
        strength = PasswordStrengthCalculator.get_strength_level(total_combinations, gpu_pwd_per_sec)
        
        return {
            'valid': True,
            'total_combinations': total_combinations,
            'charset_size': charset_size,
            'charset_description': charset_info.get('description', charset_name),
            
            'gpu_info': gpu_specs,
            'gpu_pwd_per_sec': gpu_pwd_per_sec,
            
            'avg_time_gpu': PasswordStrengthCalculator.format_time(avg_seconds_gpu),
            'max_time_gpu': PasswordStrengthCalculator.format_time(max_seconds_gpu),
            
            'avg_time_cpu': PasswordStrengthCalculator.format_time(avg_seconds_cpu),
            'max_time_cpu': PasswordStrengthCalculator.format_time(max_seconds_cpu),
            
            'strength': strength,
            
            'min_length': min_length,
            'max_length': max_length,
        }
