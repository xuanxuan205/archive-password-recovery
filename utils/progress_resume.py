import itertools
import string
from typing import Iterator, Optional, Tuple


def skip_to_position(iterator, position: int):
    for i, item in enumerate(iterator):
        if i >= position:
            yield item
            break
    for item in iterator:
        yield item


def generate_passwords_from_position(
    charset: str,
    min_length: int,
    max_length: int,
    start_position: int = 0
) -> Iterator[Tuple[str, int]]:
    current_position = 0
    
    for length in range(min_length, max_length + 1):
        length_total = len(charset) ** length
        
        if start_position < current_position + length_total:
            length_start = start_position - current_position
            
            for idx, pwd_tuple in enumerate(itertools.product(charset, repeat=length)):
                if idx < length_start:
                    continue
                
                password = ''.join(pwd_tuple)
                yield (password, current_position + idx)
                
        current_position += length_total
        
        if current_position > start_position:
            for idx, pwd_tuple in enumerate(itertools.product(charset, repeat=length)):
                password = ''.join(pwd_tuple)
                yield (password, current_position + idx)


def get_password_at_position(
    charset: str,
    min_length: int,
    max_length: int,
    position: int
) -> Optional[str]:
    current_position = 0
    
    for length in range(min_length, max_length + 1):
        length_total = len(charset) ** length
        
        if position < current_position + length_total:
            length_pos = position - current_position
            
            for idx, pwd_tuple in enumerate(itertools.product(charset, repeat=length)):
                if idx == length_pos:
                    return ''.join(pwd_tuple)
        
        current_position += length_total
    
    return None


def skip_dict_lines(wordlist: list, start_line: int) -> Iterator[Tuple[str, int]]:
    for line_num in range(start_line, len(wordlist)):
        password = wordlist[line_num].strip()
        if password:
            yield (password, line_num)


def skip_mask_combinations(
    mask_components: list,
    start_position: int
) -> Iterator[Tuple[str, int]]:
    current_position = 0
    
    for idx, combination in enumerate(itertools.product(*mask_components)):
        if idx < start_position:
            current_position += 1
            continue
        
        password = ''.join(combination)
        yield (password, current_position)
        current_position += 1


def calculate_total_combinations(
    charset: str,
    min_length: int,
    max_length: int
) -> int:
    return sum(len(charset) ** length for length in range(min_length, max_length + 1))

