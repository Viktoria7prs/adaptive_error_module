"""Утилиты для работы с БД."""

import os
import re
import json
import psycopg2
import psycopg2.extras
from datetime import datetime
from app.config import Config


def get_db_connection():
    """Возвращает подключение к PostgreSQL."""
    return psycopg2.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        dbname=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD
    )


def get_object_by_index(index):
    """Возвращает объект по индексу или None."""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT object_id, object_type, object_index FROM OBJECTS WHERE object_index = %s", (index,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return dict(row) if row else None


def create_object(object_type, object_index):
    """Создаёт новый объект и возвращает object_id."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO OBJECTS (object_type, object_index) VALUES (%s, %s) RETURNING object_id",
        (object_type, object_index)
    )
    object_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return object_id


def get_last_operation(object_id):
    """Возвращает последнюю операцию для объекта."""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("""
        SELECT operation_type, operation_time, operation_data
        FROM OPERATION_HISTORY
        WHERE object_id = %s
        ORDER BY history_id DESC LIMIT 1
    """, (object_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return dict(row) if row else None


def get_all_operations(object_id):
    """Возвращает все операции для объекта (по возрастанию времени)."""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("""
        SELECT operation_type, operation_time, operation_data
        FROM OPERATION_HISTORY
        WHERE object_id = %s
        ORDER BY operation_time ASC
    """, (object_id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [dict(row) for row in rows]


def save_error(error_code, object_id, error_message, original_message):
    """Сохраняет ошибку в журнал, возвращает error_id."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO ERRORS (error_code, object_id, error_message, original_message, received_at)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING error_id
    """, (error_code, object_id, error_message, original_message, datetime.now()))
    error_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return error_id


def save_analysis_result(error_id, object_id, generated_text):
    """Сохраняет результат анализа."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO ANALYSIS_RESULTS (error_id, object_id, generated_text)
        VALUES (%s, %s, %s)
        RETURNING result_id
    """, (error_id, object_id, generated_text))
    result_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return result_id


def get_error_reference(error_code):
    """Возвращает справочную информацию по коду ошибки."""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("""
        SELECT error_code, short_description, algorithm_name, template_id
        FROM ERROR_REFERENCE WHERE error_code = %s
    """, (error_code,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return dict(row) if row else None


def get_template(template_id):
    """Возвращает текст шаблона по ID."""
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT template_text FROM TEMPLATES WHERE template_id = %s", (template_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row['template_text'] if row else None


def get_train_numbers_by_station(station_code):
    """Возвращает список номеров составов (НС) для станции формирования."""
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT object_index FROM OBJECTS WHERE object_index LIKE %s", (station_code + '+%',))
        rows = cur.fetchall()
        
        ns_numbers = []
        for row in rows:
            parts = row[0].split('+')
            if len(parts) >= 2:
                try:
                    ns_numbers.append(int(parts[1]))
                except ValueError:
                    pass
        return ns_numbers
    except Exception as e:
        print(f"Ошибка при получении номеров составов: {e}")
        return []
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def find_train_by_locomotive(locomotive_series, locomotive_number, exclude_object_id=None):
    """Находит индекс поезда, к которому прицеплен локомотив."""
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        pattern = f'%{locomotive_series} {locomotive_number}%'
        
        query = """
            SELECT o.object_index 
            FROM OPERATION_HISTORY oh
            JOIN OBJECTS o ON oh.object_id = o.object_id
            WHERE oh.operation_data::text LIKE %s
        """
        params = [pattern]
        if exclude_object_id is not None:
            query += " AND oh.object_id != %s"
            params.append(exclude_object_id)
        query += " LIMIT 1"
        
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    except Exception as e:
        print(f"Ошибка при поиске поезда по локомотиву: {e}")
        return None
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def get_last_departure_locomotive(object_id):
    """Возвращает локомотив из последнего отправления поезда."""
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT operation_data
            FROM OPERATION_HISTORY
            WHERE object_id = %s AND operation_type = 'отправление (200)'
            ORDER BY operation_time DESC LIMIT 1
        """, (object_id,))
        
        row = cur.fetchone()
        if not row or not row[0]:
            return ('???', '???')
        
        op_data = row[0]
        raw_str = op_data.get('raw', '') if isinstance(op_data, dict) else str(op_data)
        
        match = re.search(r':\s*(\d{3})\s+(\d{5,8})', raw_str)
        return (match.group(1), match.group(2)) if match else ('???', '???')
    except Exception as e:
        print(f"Ошибка при получении локомотива отправления: {e}")
        return ('???', '???')
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def init_database():
    """Инициализирует БД (создаёт таблицы, если их нет)."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'objects')")
    exists = cur.fetchone()[0]
    
    if not exists:
        script_path = os.path.join(os.path.dirname(__file__), '..', '..', 'init_db.sql')
        with open(script_path, 'r', encoding='utf-8') as f:
            sql = f.read()
        for stmt in sql.split(';'):
            stmt = stmt.strip()
            if stmt:
                cur.execute(stmt)
        conn.commit()
        print("База данных инициализирована")
    else:
        print("Таблицы уже существуют")
    
    cur.close()
    conn.close()