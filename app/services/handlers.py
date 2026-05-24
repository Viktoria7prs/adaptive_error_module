"""Алгоритмы анализа конкретных ошибок."""
import re
from datetime import datetime, timedelta
from app.services.parser_original_message import (
    extract_train_number, extract_locomotive, extract_operation_datetime,
    extract_vs, extract_depo_and_tab_number, extract_attendance_time,
    extract_message_type, extract_object_index
)
from app.services.db_utils import (
    get_last_operation, get_train_numbers_by_station,
    find_train_by_locomotive, get_last_departure_locomotive
)
from app.services.utils import format_datetime, parse_time, format_date, format_time

SEQUENCE_RULES = {
    ('201', '200'): 'готовность к отправлению (205)',
    ('208', '201'): 'отправление (200)',
    ('205', '201'): 'отправление (200)',
}

def analyze_time_gap(object_id, original_message):
    last_op = get_last_operation(object_id)
    msg_time_str = extract_operation_datetime(original_message)

    last_op_time_str = last_op['operation_time']                 
    
    msg_dt = parse_time(msg_time_str)
    last_dt = parse_time(last_op_time_str)
    
    if msg_dt <= last_dt:
        recommended_dt = last_dt + timedelta(minutes=1)
    else:
        recommended_dt = msg_dt  
    
    recommended_time_str = recommended_dt.strftime("%d %m %H %M")
    
    return {
        'operation_date': format_date(msg_time_str),
        'operation_time': format_time(msg_time_str),
        'last_operation_type': last_op['operation_type'],
        'last_operation_date': format_date(last_op_time_str),
        'last_operation_time': format_time(last_op_time_str),
        'recommended_date': format_date(recommended_time_str),
        'recommended_time': format_time(recommended_time_str)
    }

def analyze_sequence(object_id, original_message):
    last_op = get_last_operation(object_id)
    last_op_type = last_op['operation_type']
    attempted = extract_message_type(original_message)
    
    code_match = re.search(r'\((\d+)\)', last_op_type)
    last_op_code = code_match.group(1)
    
    msg_map = {
        '200': 'отправление поезда (200)',
        '201': 'прибытие поезда (201)',
        '205': 'готовность к отправлению (205)',
        '208': 'формирование (208)'
    }
    attempted_desc = msg_map.get(attempted, f'сообщение {attempted}')
    
    missing = SEQUENCE_RULES.get((last_op_code, attempted))
    if missing is None:
        missing = 'проверьте технологическую последовательность'
    
    object_index = extract_object_index(original_message)  
    return {
        'object_index': object_index,
        'last_operation_type': last_op_type,
        'attempted_operation': attempted_desc,
        'missing_operation': missing
    }


def analyze_index_exists_advanced(object_id, original_message):
    """*O464: умный подбор порядкового номера состава."""
    object_index = extract_object_index(original_message)
    if not object_index:
        return {'current_ns': '???', 'station1': '???', 'last_ns': '???', 'suggested_index': 'некорректный формат'}
    
    parts = object_index.split('+')
    if len(parts) != 3:
        return {'current_ns': '???', 'station1': '???', 'last_ns': '???', 'suggested_index': 'некорректный формат'}
    
    station1, current_ns_str, station2 = parts
    ns_numbers = get_train_numbers_by_station(station1)
    
    if ns_numbers:
        max_ns = max(ns_numbers)
        suggested_ns = max_ns + 1
        last_ns_str = f"{max_ns:03d}"
    else:
        suggested_ns = int(current_ns_str) + 1
        last_ns_str = "нет"
    
    suggested_index = f"{station1}+{suggested_ns:03d}+{station2}"
    
    return {
        'current_ns': current_ns_str,
        'station1': station1,
        'last_ns': last_ns_str,
        'suggested_index': suggested_index
    }


def analyze_wrong_vs(object_id, original_message):
    """*O298: неверный вид следования для номера поезда."""
    train_number = extract_train_number(original_message) or '???'
    actual_vs = extract_vs(original_message) or '???'
    
    try:
        num = int(train_number)
    except (ValueError, TypeError):
        num = 0
    
    if 6001 <= num <= 6998 or 7001 <= num <= 7098:
        expected_vs = "1"
    elif 8101 <= num <= 8498:
        expected_vs = "1, 3, 4"
    elif 8901 <= num <= 8918:
        expected_vs = "2, 3, 4"
    elif 1 <= num <= 9998:
        expected_vs = "1, 2, 6, 7"
    else:
        expected_vs = "1"
    
    return {'train_number': train_number, 'actual_vs': actual_vs, 'expected_vs': expected_vs}


def analyze_locomotive_already_used(object_id, original_message):
    """*O281: локомотив уже прицеплен к другому поезду."""
    loco_series, loco_number = extract_locomotive(original_message)
    
    if loco_series is None or loco_number is None:
        return {'loco_series': '???', 'loco_number': '???', 'other_train_index': '???'}
    
    other_train_index = find_train_by_locomotive(loco_series, loco_number, exclude_object_id=object_id)
    
    return {
        'loco_series': loco_series,
        'loco_number': loco_number,
        'other_train_index': other_train_index
    }


def analyze_not_last_operation(object_id, original_message):
    last_op = get_last_operation(object_id)
    dt_str = last_op['operation_time']
    return {
        'last_operation_type': last_op['operation_type'],
        'last_operation_date': format_date(dt_str),
        'last_operation_time': format_time(dt_str)
    }


def analyze_locomotive_mismatch(object_id, original_message):
    """*O565: несоответствие локомотива при прибытии."""
    dep_loco_series, dep_loco_number = get_last_departure_locomotive(object_id)
    arr_loco_series, arr_loco_number = extract_locomotive(original_message)
    
    if arr_loco_series is None:
        arr_loco_series = '???'
        arr_loco_number = '???'
    
    object_index = extract_object_index(original_message) 
    
    return {
        'object_index': object_index,
        'dep_loco_series': dep_loco_series,
        'dep_loco_number': dep_loco_number,
        'arr_loco_series': arr_loco_series,
        'arr_loco_number': arr_loco_number
    }


def default_algorithm(object_id, original_message):
    """Универсальный алгоритм для остальных ошибок."""
    result = {
        'object_index': extract_object_index(original_message),
        'message_type': extract_message_type(original_message),
        'operation_time': format_datetime(extract_operation_datetime(original_message) or ''),
    }
    
    obj_idx = result['object_index']
    if obj_idx and '+' in obj_idx:
        parts = obj_idx.split('+')
        if len(parts) >= 3:
            result['station1'] = parts[0]
            result['station2'] = parts[2]
            result['ns'] = parts[1]
    
    now = datetime.now()
    result['current_time'] = format_datetime(now.strftime('%d %m %H %M'))
    
    tn = extract_train_number(original_message)
    if tn:
        result['train_number'] = tn
    
    ls, ln = extract_locomotive(original_message)
    if ls:
        result['loco_series'] = ls
        result['loco_number'] = ln
    
    vs = extract_vs(original_message)
    if vs:
        result['actual_vs'] = vs
    
    depo, tab = extract_depo_and_tab_number(original_message)
    if depo:
        result['depo'] = depo
        result['tab_number'] = tab
    
    at = extract_attendance_time(original_message)
    if at:
        result['attendance_time'] = at
    
    return result