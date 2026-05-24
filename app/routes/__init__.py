"""API маршруты для обработки ошибок."""

from datetime import datetime
from collections import defaultdict
from flask import Blueprint, request, jsonify
from app.services.parser_error_message import parse_error_message
from app.services.db_utils import (
    get_object_by_index, create_object, save_error,
    get_error_reference, get_template, save_analysis_result
)
from app.services.handlers import (
    analyze_time_gap, analyze_sequence, analyze_index_exists_advanced,
    analyze_wrong_vs, analyze_locomotive_already_used,
    analyze_not_last_operation, analyze_locomotive_mismatch,
    default_algorithm
)

error_bp = Blueprint('error', __name__, url_prefix='/api/v1/errors')

# Соответствие имён алгоритмов из БД и функций
ALGORITHMS = {
    'analyze_time_gap': analyze_time_gap,
    'analyze_sequence': analyze_sequence,
    'analyze_index_exists_advanced': analyze_index_exists_advanced,
    'analyze_wrong_vs': analyze_wrong_vs,
    'analyze_locomotive_already_used': analyze_locomotive_already_used,
    'analyze_not_last_operation': analyze_not_last_operation,
    'analyze_locomotive_mismatch': analyze_locomotive_mismatch,
    'default_algorithm': default_algorithm,
}


@error_bp.route('/analyze', methods=['POST'])
def analyze():
    """Анализирует сырое сообщение об ошибке и возвращает понятный текст."""
    data = request.get_json()
    error_message = data['error_message']
    original_message = data['original_message'] 

    parsed = parse_error_message(error_message)
    if not parsed.get('error_code') or not parsed.get('object_index'):
        return jsonify({'error': 'Не удалось распарсить сообщение'}), 422

    error_code = parsed['error_code']
    object_index = parsed['object_index']

    # Поиск или создание объекта
    obj = get_object_by_index(object_index)
    object_id = obj['object_id'] if obj else create_object('поезд', object_index)

    # Сохранение ошибки
    error_id = save_error(error_code, object_id, error_message, original_message)

    # Получение справочной информации
    ref = get_error_reference(error_code)
    if not ref:
        generated_text = f"Неизвестная ошибка с кодом {error_code}. Обратитесь к технологу."
        short_desc = "Неизвестная ошибка"
    else:
        short_desc = ref['short_description']
        algorithm_func = ALGORITHMS.get(ref['algorithm_name'], default_algorithm)
        template_text = get_template(ref['template_id'])

        variables = algorithm_func(object_id, original_message)

        safe_vars = defaultdict(lambda: '???', variables)
        generated_text = template_text.format_map(safe_vars)

    save_analysis_result(error_id, object_id, generated_text)

    return jsonify({
        'error_id': error_id,
        'error_code': error_code,
        'object_index': object_index,
        'short_description': short_desc,
        'generated_text': generated_text,
        'analyzed_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }), 200