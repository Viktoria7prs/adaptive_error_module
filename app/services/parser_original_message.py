"""Парсер исходного сообщения (200, 201, 205, 208, 333 и т.д.)"""

import re


def extract_train_number(msg):
    """Извлекает номер поезда (4-6 цифр). Пример: '6500'."""
    if not msg:
        return None
    match = re.search(r'\(:\d{3}\s+(\d{4,6})', msg)
    return match.group(1) if match else None


def extract_locomotive(msg):
    """Извлекает серию и номер локомотива. Пример: ('240', '00002771')."""
    if not msg:
        return None, None
    match = re.search(r':\s*(\d{3})\s+(\d{5,8})', msg)
    return match.group(1), match.group(2) if match else (None, None)


def extract_operation_datetime(msg):
    """Извлекает дату и время операции из исходного сообщения."""
    if not msg:
        return None
    first_line = msg.strip().split('\n')[0]
    parts = first_line.split()
    if len(parts) >= 9:
        day, month, hour, minute = parts[5], parts[6], parts[7], parts[8]
        if (day.isdigit() and month.isdigit() and hour.isdigit() and minute.isdigit()):
            return f"{day} {month} {hour} {minute}"
    return None


def extract_vs(msg):
    """Извлекает вид следования (ВС). Пример: '1'."""
    if not msg:
        return None
    match = re.search(r':\s*\d{3}\s+\d{5,8}\s+(\d)\s', msg)
    return match.group(1) if match else None


def extract_depo_and_tab_number(msg):
    """Извлекает депо и табельный номер. Пример: ('8807', '12345')."""
    if not msg:
        return None, None
    match = re.search(r':\s*\d{3}\s+\d{5,8}\s+\d\s+\d{2}\s+\d{2}\s+(\d{4})\s+(\d{5})', msg)
    return match.group(1), match.group(2) if match else (None, None)


def extract_attendance_time(msg):
    """Извлекает время явки бригады. Пример: '18 00'."""
    if not msg:
        return None
    match = re.search(r':\s*\d{3}\s+\d{5,8}\s+\d\s+(\d{2})\s+(\d{2})', msg)
    return f"{match.group(1)} {match.group(2)}" if match else None


def extract_message_type(msg):
    """Извлекает тип сообщения (200, 201, 202, 203, 205, 208, 333)."""
    if not msg:
        return None
    match = re.search(r'\(:(\d{3})\s', msg)
    return match.group(1) if match else None


def extract_object_index(msg):
    """Извлекает индекс поезда из исходного сообщения."СТАН1+НС+СТАН2"."""
    if not msg:
        return None
    match = re.search(r'\(:\d{3}\s+\d{4,6}\s+(\d{5,})\s+(\d{3})\s+(\d{8,})', msg)
    if match:
        return f"{match.group(1)}+{match.group(2)}+{match.group(3)}"
    return None


def parse_original_message_full(msg):
    """Возвращает все извлечённые данные в виде словаря."""
    if not msg:
        return {}
    
    result = {}
    
    tn = extract_train_number(msg)
    if tn:
        result['train_number'] = tn
    
    ls, ln = extract_locomotive(msg)
    if ls:
        result['loco_series'] = ls
        result['loco_number'] = ln
    
    dt = extract_operation_datetime(msg)
    if dt:
        result['datetime_str'] = dt
    
    vs = extract_vs(msg)
    if vs:
        result['actual_vs'] = vs
    
    depo, tab = extract_depo_and_tab_number(msg)
    if depo:
        result['depo'] = depo
        result['tab_number'] = tab
    
    at = extract_attendance_time(msg)
    if at:
        result['attendance_time'] = at
    
    msg_type = extract_message_type(msg)
    if msg_type:
        result['message_type'] = msg_type
    
    obj_idx = extract_object_index(msg)
    if obj_idx:
        result['object_index'] = obj_idx
    
    return result