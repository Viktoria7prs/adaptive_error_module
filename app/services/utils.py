"""
Утилиты для работы с датой и временем.
"""

from datetime import datetime


def format_datetime(dt_str):
    """Преобразует 'ДД ММ ЧЧ ММ' в 'ДД.ММ ЧЧ:ММ'."""
    if not dt_str or dt_str in ('неизвестно', '???'):
        return dt_str
    
    parts = dt_str.strip().split()
    if len(parts) == 4:
        day, month, hour, minute = parts
        return f"{day}.{month} {hour}:{minute}"
    return dt_str

def format_date(dt_str):
    """Из 'ДД ММ ЧЧ ММ' возвращает 'ДД.ММ'"""
    if not dt_str or dt_str in ('неизвестно', '???'):
        return dt_str
    parts = dt_str.strip().split()
    if len(parts) == 4:
        day, month = parts[0], parts[1]
        return f"{day}.{month}"
    return dt_str

def format_time(dt_str):
    """Из 'ДД ММ ЧЧ ММ' возвращает 'ЧЧ:ММ'"""
    if not dt_str or dt_str in ('неизвестно', '???'):
        return dt_str
    parts = dt_str.strip().split()
    if len(parts) == 4:
        hour, minute = parts[2], parts[3]
        return f"{hour}:{minute}"
    return dt_str

def parse_time(time_str):
    """Преобразует 'ДД ММ ЧЧ ММ' в datetime."""
    if not time_str:
        raise ValueError("Пустая строка")
    
    parts = time_str.strip().split()
    if len(parts) != 4:
        raise ValueError(f"Ожидалось 4 числа, получено {len(parts)}")
    
    day, month, hour, minute = map(int, parts)
    year = datetime.now().year
    
    if not (1 <= month <= 12):
        raise ValueError(f"Месяц {month} вне диапазона")
    if not (1 <= day <= 31):
        raise ValueError(f"День {day} вне диапазона")
    
    return datetime(year, month, day, hour, minute)