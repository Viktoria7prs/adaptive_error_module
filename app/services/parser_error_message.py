import re

def parse_error_message(error_message):
    """Парсит сообщение об ошибке из АСОУП. Извлекает дату, тип сообщения, индекс поезда, код ошибки."""
    result = {
        'datetime_str': None,
        'message_type': None,
        'object_index': None,
        'error_code': None
    }
    
    lines = error_message.strip().split('\n')
    if not lines:
        return result
    
    # Служебный блок: (:0497 ВЦ МОСК 109609101 25 02 17 39 001:
    parts = lines[0].split()
    if len(parts) >= 8:
        result['datetime_str'] = f"{parts[4]} {parts[5]} {parts[6]} {parts[7]}"
    
    # Строка Ю1: Ю1 0009 201 000104+001+210201
    for line in lines:
        if line.startswith('Ю1'):
            sub = line.split()
            if len(sub) >= 4:
                result['message_type'] = sub[2]
                result['object_index'] = sub[3]
            break
    
    # Строка Ю2: Ю2 *O004 Больше 12 часов
    for line in lines:
        if line.startswith('Ю2'):
            match = re.search(r'\*O\d{3}', line)
            if match:
                result['error_code'] = match.group(0)
            break
    
    return result