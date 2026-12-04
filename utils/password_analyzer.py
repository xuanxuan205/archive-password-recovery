import re
import string
from typing import Dict, List, Tuple
from collections import Counter

def analyze_password_strength(password: str) -> Dict:
    if not password:
        return {'strength': '弱', 'score': 0, 'feedback': ['密码为空'], 'details': {}}
    
    feedback = []
    details = {}
    length = len(password)
    score = 0
    max_score = 10
    
    if length >= 16:
        score += 3
        feedback.append("✓ 密码长度优秀（≥16位）")
    elif length >= 12:
        score += 2
        feedback.append("✓ 密码长度良好（≥12位）")
    elif length >= 8:
        score += 1
        feedback.append("⚠ 密码长度一般（≥8位）")
    else:
        feedback.append("✗ 密码长度过短（<8位）")
    details['length'] = length
    
    has_lower = bool(re.search(r'[a-z]', password))
    has_upper = bool(re.search(r'[A-Z]', password))
    has_digit = bool(re.search(r'\d', password))
    has_special = bool(re.search(r'[^a-zA-Z0-9]', password))
    
    char_types = sum([has_lower, has_upper, has_digit, has_special])
    
    if char_types == 4:
        score += 3
        feedback.append("✓ 包含所有字符类型（大小写字母、数字、特殊字符）")
    elif char_types == 3:
        score += 2
        feedback.append("✓ 包含3种字符类型")
    elif char_types == 2:
        score += 1
        feedback.append("⚠ 仅包含2种字符类型")
    else:
        feedback.append("✗ 字符类型单一")
    
    details['has_lowercase'] = has_lower
    details['has_uppercase'] = has_upper
    details['has_digits'] = has_digit
    details['has_special'] = has_special
    details['char_type_count'] = char_types
    
    weak_patterns = []
    
    if password.isdigit():
        weak_patterns.append("纯数字密码")
        score -= 2
    elif password.isalpha():
        weak_patterns.append("纯字母密码")
        score -= 1
    
    consecutive_chars = 0
    for i in range(len(password) - 2):
        if ord(password[i+1]) == ord(password[i]) + 1 and ord(password[i+2]) == ord(password[i]) + 2:
            consecutive_chars += 1
    if consecutive_chars > 0:
        weak_patterns.append(f"包含{consecutive_chars}组连续字符")
        score -= 1
    
    char_counts = Counter(password)
    most_common_count = char_counts.most_common(1)[0][1] if char_counts else 0
    if most_common_count > length * 0.4:
        weak_patterns.append("字符重复度过高")
        score -= 1
    
    common_weak = ['password', '123456', '12345678', 'qwerty', 'abc123', 'password123', 'admin', 'welcome']
    if password.lower() in common_weak:
        weak_patterns.append("常见弱密码")
        score -= 3
    
    if weak_patterns:
        feedback.append(f"✗ 检测到弱密码模式: {', '.join(weak_patterns)}")
    
    details['weak_patterns'] = weak_patterns
    
    entropy = calculate_entropy(password)
    details['entropy'] = round(entropy, 2)
    
    if entropy >= 60:
        score += 2
        feedback.append("✓ 密码熵值很高")
    elif entropy >= 40:
        score += 1
        feedback.append("⚠ 密码熵值中等")
    else:
        feedback.append("✗ 密码熵值较低")
    
    score = max(0, min(max_score, score))
    
    if score >= 8:
        strength = "非常强"
        strength_color = "#27ae60"
    elif score >= 6:
        strength = "强"
        strength_color = "#3498db"
    elif score >= 4:
        strength = "中等"
        strength_color = "#f39c12"
    elif score >= 2:
        strength = "弱"
        strength_color = "#e74c3c"
    else:
        strength = "非常弱"
        strength_color = "#c0392b"
    
    details['score'] = score
    details['max_score'] = max_score
    details['strength_color'] = strength_color
    
    suggestions = generate_suggestions(password, details)
    if suggestions:
        feedback.append("💡 改进建议:")
        feedback.extend([f"  • {s}" for s in suggestions])
    
    return {
        'strength': strength,
        'score': score,
        'max_score': max_score,
        'feedback': feedback,
        'details': details,
        'suggestions': suggestions
    }

def calculate_entropy(password: str) -> float:
    if not password:
        return 0.0
    
    char_set_size = 0
    if re.search(r'[a-z]', password):
        char_set_size += 26
    if re.search(r'[A-Z]', password):
        char_set_size += 26
    if re.search(r'\d', password):
        char_set_size += 10
    if re.search(r'[^a-zA-Z0-9]', password):
        char_set_size += 33
    
    if char_set_size == 0:
        return 0.0
    
    entropy = len(password) * (char_set_size.bit_length())
    return entropy

def generate_suggestions(password: str, details: Dict) -> List[str]:
    suggestions = []
    
    if details.get('length', 0) < 12:
        suggestions.append("增加密码长度至至少12位")
    
    if not details.get('has_uppercase', False):
        suggestions.append("添加大写字母")
    
    if not details.get('has_digits', False):
        suggestions.append("添加数字")
    
    if not details.get('has_special', False):
        suggestions.append("添加特殊字符（如 !@#$%^&*）")
    
    if details.get('weak_patterns'):
        suggestions.append("避免使用连续字符或重复字符")
        suggestions.append("避免使用常见密码和字典词")
    
    return suggestions

def analyze_password_pattern(password: str) -> Dict:
    patterns = {
        'has_date': False,
        'has_name': False,
        'has_phone': False,
        'has_email_part': False,
        'pattern_type': 'unknown'
    }
    
    date_patterns = [
        r'\d{4}',
        r'\d{6}',
        r'\d{8}',
    ]
    for pattern in date_patterns:
        if re.search(pattern, password):
            patterns['has_date'] = True
            break
    
    if re.search(r'1[3-9]\d{9}', password):
        patterns['has_phone'] = True
    
    if '@' in password or re.search(r'[a-zA-Z]+@', password):
        patterns['has_email_part'] = True
    
    if password.isdigit():
        patterns['pattern_type'] = 'numeric'
    elif password.isalpha():
        patterns['pattern_type'] = 'alphabetic'
    elif password.isalnum():
        patterns['pattern_type'] = 'alphanumeric'
    elif any(c in string.punctuation for c in password):
        patterns['pattern_type'] = 'mixed'
    
    return patterns

def estimate_crack_time(password: str, attempts_per_second: int = 1000000) -> Dict:
    length = len(password)
    char_set_size = 0
    
    if re.search(r'[a-z]', password):
        char_set_size += 26
    if re.search(r'[A-Z]', password):
        char_set_size += 26
    if re.search(r'\d', password):
        char_set_size += 10
    if re.search(r'[^a-zA-Z0-9]', password):
        char_set_size += 33
    
    if char_set_size == 0:
        return {'seconds': 0, 'minutes': 0, 'hours': 0, 'days': 0, 'years': 0}
    
    total_combinations = sum(char_set_size ** i for i in range(1, length + 1))
    
    average_attempts = total_combinations / 2
    
    seconds = average_attempts / attempts_per_second
    minutes = seconds / 60
    hours = minutes / 60
    days = hours / 24
    years = days / 365
    
    return {
        'seconds': round(seconds, 2),
        'minutes': round(minutes, 2),
        'hours': round(hours, 2),
        'days': round(days, 2),
        'years': round(years, 2),
        'total_combinations': f"{total_combinations:.2e}",
        'attempts_per_second': attempts_per_second
    }