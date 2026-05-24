-- =====================================================
-- Инициализация базы данных 
-- =====================================================

DROP TABLE IF EXISTS ANALYSIS_RESULTS CASCADE;
DROP TABLE IF EXISTS ERRORS CASCADE;
DROP TABLE IF EXISTS OPERATION_HISTORY CASCADE;
DROP TABLE IF EXISTS OBJECTS CASCADE;
DROP TABLE IF EXISTS ERROR_REFERENCE CASCADE;
DROP TABLE IF EXISTS TEMPLATES CASCADE;

-- =====================================================
-- 1. СОЗДАНИЕ ТАБЛИЦ
-- =====================================================

CREATE TABLE OBJECTS (
    object_id SERIAL PRIMARY KEY,
    object_type VARCHAR(30) NOT NULL,
    object_index VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE OPERATION_HISTORY (
    history_id SERIAL PRIMARY KEY,
    object_id INTEGER NOT NULL REFERENCES OBJECTS(object_id) ON DELETE CASCADE,
    operation_type VARCHAR(50) NOT NULL,
    operation_time VARCHAR(20) NOT NULL,
    operation_data TEXT
);

CREATE TABLE TEMPLATES (
    template_id INTEGER PRIMARY KEY,
    template_text TEXT NOT NULL
);

CREATE TABLE ERROR_REFERENCE (
    error_code VARCHAR(20) PRIMARY KEY,
    short_description VARCHAR(255) NOT NULL,
    algorithm_name VARCHAR(50) NOT NULL,
    template_id INTEGER NOT NULL REFERENCES TEMPLATES(template_id)
);

CREATE TABLE errors (
    error_id SERIAL PRIMARY KEY,
    error_code VARCHAR(20) NOT NULL REFERENCES error_reference(error_code),
    object_id INTEGER NOT NULL REFERENCES objects(object_id),
    error_message TEXT NOT NULL,
    original_message TEXT NOT NULL,   
    received_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE ANALYSIS_RESULTS (
    result_id SERIAL PRIMARY KEY,
    error_id INTEGER NOT NULL REFERENCES ERRORS(error_id) ON DELETE CASCADE,
    object_id INTEGER NOT NULL REFERENCES OBJECTS(object_id),
    generated_text TEXT NOT NULL,
    analyzed_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- 2. НАПОЛНЕНИЕ ТАБЛИЦ: ШАБЛОНЫ И СПРАВОЧНИК ОШИБОК
-- =====================================================

INSERT INTO TEMPLATES (template_id, template_text) VALUES
(1, 'Указанная дата и время операции {operation_date} в {operation_time} не могут быть раньше или равными дате и времени последней операции с поездом. Последняя операция: {last_operation_type} {last_operation_date} в {last_operation_time}. Укажите дату и время после {last_operation_date} {last_operation_time}. Рекомендуется отправить сообщение с датой и временем не ранее {recommended_date} {recommended_time}.'),
(2, 'Нарушена последовательность операций для поезда {object_index}. Последняя выполненная операция: {last_operation_type}. Для выполнения операции {attempted_operation} необходимо сначала выполнить {missing_operation}. После этого повторите попытку отправки сообщения {attempted_operation}.'),
(3, 'Поезд с порядковым номером {current_ns} уже был сформирован на станции {station1}. Последний сформированный поезд на данной станции имеет порядковый номер {last_ns}. Отправьте сообщение о формировании поезда с индексом {suggested_index}.'),
(4, 'Для поезда с номером {train_number} вид следования локомотива должен быть {expected_vs}, а указан {actual_vs}. Измените код вида следования (ВС) в информационной фразе.'),
(5, 'Локомотив {loco_series} {loco_number} уже прицеплен к поезду {other_train_index}. Сначала выполните отцепку от этого поезда или используйте другой локомотив.'),
(6, 'Невозможно отменить данную операцию, так как после нее были выполнены другие операции. Сначала отмените более позднее событие: {last_operation_type} {last_operation_date} в {last_operation_time}.'),
(7, 'Поезд с индексом {object_index} был отправлен с локомотивом {dep_loco_series} {dep_loco_number}. Прибытие указано с локомотивом {arr_loco_series} {arr_loco_number}. Укажите в прибытии локомотив, с которым поезд был отправлен.');

INSERT INTO ERROR_REFERENCE (error_code, short_description, algorithm_name, template_id) VALUES
('*O006', 'ДАТА И ВРЕМЯ', 'analyze_time_gap', 1),
('*O215', 'НАРУШЕНА ПОСЛЕД. ОПЕРАЦИЙ', 'analyze_sequence', 2),
('*O464', 'УТОЧНИТЕ ПОРЯДКОВЫЙ НОМЕР СОСТАВА', 'analyze_index_exists_advanced', 3),
('*O298', 'НЕВЕРНЫЙ ВИД СЛЕДОВАНИЯ ДЛЯ НОМЕРА ПОЕЗДА', 'analyze_wrong_vs', 4),
('*O281', 'ЛОКОМОТИВ С ПОЕЗДОМ', 'analyze_locomotive_already_used', 5),
('*O233', 'НЕ ПОСЛ. ОПЕРАЦИЯ', 'analyze_not_last_operation', 6),
('*O565', 'НЕСООТВЕТСТВИЕ ЛОКОМОТИВА', 'analyze_locomotive_mismatch', 7);

INSERT INTO TEMPLATES (template_id, template_text) VALUES
(8, 'Время операции ({operation_time}) отличается от текущего более чем на 12 часов ({diff_time}). Рекомендуется отправить сообщение с временем не ранее {min_allowed_time}.'),
(9, 'Указанное время операции {operation_time} находится в будущем. Укажите время {current_time} или раньше.'),
(10, 'Бригада {depo}+{tab_number} явилась в {attendance_time}. Время ожидания до отправления ({operation_time}) превышает норму. При необходимости оформите приказ на продление.'),
(11, 'Бригада {depo}+{tab_number} работает уже {actual_hours} часов, что превышает допустимую норму {norm_hours} часов. Дальнейшая работа запрещена. Требуется смена бригады.'),
(12, 'Отменяемое сообщение датировано {operation_date}. Отмена операций за предыдущие отчётные сутки запрещена.'),
(13, 'В сообщении отсутствует обязательная информация о локомотиве и бригаде. Добавьте данные о серии, номере локомотива, виде следования и бригаде.'),
(14, 'Обнаружены нецифровые символы в поле даты/времени: {field_value}. Исправьте значение. Допустимый формат ДД ММ ЧЧ ММ.'),
(15, 'Поле направления (КН) должно содержать 1 цифру, код станции или два кода через "+". Вы указали {kn_value}. Исправьте значение.'),
(16, 'Неверный формат поля «Парк/Путь». Ожидается вид ХХ/ХХ. В сообщении указано: {field_value}. Исправьте поле в соответствии с форматом.'),
(17, 'Станция формирования совпадает со станцией назначения ({station_code}). Проверьте правильность индекса поезда.'),
(18, 'Поезд с индексом {object_index} был расформирован в {last_operation_time}. Операции с ним невозможны.'),
(19, 'Локомотив {loco_series} {loco_number} оформлен с признаком пересылки (в ремонт). Использование его для работы с поездами запрещено.'),
(20, 'Поезд {object_index} находится на станции назначения. Вы пытаетесь выполнить операцию {attempted_operation}, которая невозможна. Выполните операцию расформирования.'),
(21, 'Код станции назначения {station2} не найден в справочнике ЕСР. Проверьте правильность кода.'),
(22, 'Код станции формирования {station1} не найден в справочнике ЕСР. Проверьте правильность кода.'),
(23, 'Номер поезда {train_number} не соответствует допустимым диапазонам нумерации. Допустимые диапазоны: {allowed_ranges}. Проверьте правильность номера.'),
(24, 'Номер состава должен быть в диапазоне 001–950. Вы указали {ns}. Исправьте значение.'),
(25, 'Код депо {depo} не найден в справочнике. Укажите корректный код депо.'),
(26, 'Серия локомотива {loco_series} не найдена в справочнике. Проверьте правильность серии.'),
(27, 'Для вида следования ВС=5 необходимо указать причину пересылки в формате "5+XXX". Добавьте код причины после цифры 5.'),
(28, 'Вид следования {input_vs} недопустим для поезда №{train_number}. Для данной категории должен быть указан код {expected_vs}. Исправьте поле ВС.'),
(29, 'Не указан табельный номер машиниста. Заполните поле ТН в формате XXXXX.'),
(30, 'Не указано депо приписки бригады. Добавьте код депо в формате XXXX.'),
(31, 'Это сообщение уже было отправлено ранее в {last_operation_time}. Повторная отправка не требуется.'),
(32, 'Поезд с индексом {object_index} уже был сформирован {last_operation_time} и ещё не расформирован. Повторное формирование невозможно.'),
(33, 'Поезд с индексом {object_index} не найден в системе. Сначала сформируйте поезд (226), затем выполните отправление (200).'),
(34, 'Станция {station_code} является тупиковой. Операция "проследование" невозможна. Используйте сообщение 201 (прибытие) или 200 (отправление).'),
(35, 'Поезд с индексом {other_train_index} проследует станцию в {other_train_time}. Вы не можете проследовать в {operation_time} — интервал менее {min_interval} минут. Рекомендуемое время проследования: {suggested_time} или позже.'),
(36, 'Поезд был готов к отправлению (205) в {last_operation_time}. Расформирование после готовности невозможно. Сначала отмените готовность сообщением 333/205.'),
(37, 'Перед расформированием необходимо отцепить локомотив. Укажите признак отцепки (I=1). У вас указан признак {actual_i}.'),
(38, 'Расформирование возможно только на станции назначения {station2}. Вы пытаетесь расформировать на станции {current_station}. Измените индекс поезда на {suggested_index} и отправьте сообщение о расформировании (203) заново.');

INSERT INTO ERROR_REFERENCE (error_code, short_description, algorithm_name, template_id) VALUES
('*O004', 'БОЛЬШЕ 12 ЧАСОВ', 'default_algorithm', 8),
('*O005', 'БОЛЬШЕ ТЕК.', 'default_algorithm', 9),
('*O567', 'ПЕРЕСИДКА', 'default_algorithm', 10),
('*O568', 'ВРЕМЯ РАБОТЫ БРИГАДЫ', 'default_algorithm', 11),
('*O232', 'ЗАПРЕТ ОТМЕНЫ', 'default_algorithm', 12),
('*O031', 'ОТСУТСТВУЕТ ОБЯЗАТЕЛЬНАЯ ИНФОРМАЦИОННАЯ ФРАЗА', 'default_algorithm', 13),
('*O032', 'ОШИБКА ФОРМАТА ПОЛЯ', 'default_algorithm', 14),
('*O528', 'НЕДОПУСТИМЫЙ ФОРМАТ', 'default_algorithm', 15),
('*O529', 'НЕДОПУСТИМЫЙ ФОРМАТ', 'default_algorithm', 16),
('*O145', 'РАВЕНСТВО СТАНЦИЙ', 'default_algorithm', 17),
('*O198', 'НЕТ В ПОЕЗДНОЙ МОДЕЛИ', 'default_algorithm', 18),
('*O367', 'ПЕРЕСЫЛКА В РЕМОНТ', 'default_algorithm', 19),
('*O416', 'СТАНЦИЯ НАЗНАЧЕНИЯ', 'default_algorithm', 20),
('*O017', 'НЕДОПУСТИМАЯ СТАНЦИЯ НАЗНАЧЕНИЯ', 'default_algorithm', 21),
('*O018', 'НЕДОПУСТИМАЯ СТАНЦИЯ ФОРМИРОВАНИЯ', 'default_algorithm', 22),
('*O019', 'НЕДОПУСТИМЫЙ НОМЕР ПОЕЗДА', 'default_algorithm', 23),
('*O020', 'НЕДОПУСТИМЫЙ НОМЕР СОСТАВА', 'default_algorithm', 24),
('*O187', 'ДЕПО НЕТ В НСИ', 'default_algorithm', 25),
('*O209', 'НЕДОП. ЗНАЧЕНИЕ СЕРИИ ЛОКОМОТИВА', 'default_algorithm', 26),
('*O264', 'ОТСУСТВУЕТ ПРИЧИНА ПЕРЕСЫЛКИ', 'default_algorithm', 27),
('*O536', 'УКАЖИТЕ ТАБЕЛЬНЫЙ НОМЕР', 'default_algorithm', 29),
('*O537', 'УКАЖИТЕ ДЕПО ПРИПИСКИ', 'default_algorithm', 30),
('*O024', 'НЕТ В ПМД', 'default_algorithm', 33),
('*O177', 'ПОВТОРНЫЙ ВВОД', 'default_algorithm', 31),
('*O417', 'ИНДЕКС ПОЕЗДА ЕСТЬ В БД', 'default_algorithm', 32),
('*O283', 'НЕДОПУСТИМЫЙ ВИД СЛЕДОВАНИЯ', 'default_algorithm', 28),
('*O322', 'НЕДОПУСТИМЫЙ ИНТЕРВАЛ', 'default_algorithm', 35),
('*O702', 'ТУПИКОВАЯ СТАНЦИЯ', 'default_algorithm', 34),
('*O502', 'ПОСЛ. ОПЕР. - ГОТОВНОСТЬ', 'default_algorithm', 36),
('*O503', 'НЕ СТАНЦИЯ НАЗНАЧЕНИЯ', 'default_algorithm', 38),
('*O504', 'ЛОКОМОТИВ НЕ ОТЦЕПЛЕН', 'default_algorithm', 37);

-- =====================================================
-- 3. НАПОЛНЕНИЕ ТАБЛИЦ: ОБЪЕКТЫ И ИСТОРИЯ ОПЕРАЦИЙ
-- =====================================================

INSERT INTO OBJECTS (object_type, object_index) VALUES
('поезд', '42617221+096+14273633'),
('поезд', '25268901+128+21092637'),
('поезд', '52739122+055+41320900'),
('поезд', '52739122+056+53618388'),
('поезд', '52739122+057+32991002'),
('поезд', '80015243+112+16371514'),
('поезд', '80015243+113+92061731'), 
('поезд', '54113398+009+11825172'),
('поезд', '58922220+019+21738153');

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'проследование (202)', '25 02 18 00', 
'(:202 2105 42617221 096 14273633 25 02 18 00 01/02: 240 00002771 1 18 00 8807 12345 ИВАНОВ:)'
FROM objects WHERE object_index = '42617221+096+14273633';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'прибытие (201)', '25 02 16 00',
'(:201 3201 25268901 128 21092637 25 02 16 00 02/03: 240 00002771 1 16 00 8810 54321 ПЕТРОВ:)'
FROM objects WHERE object_index = '25268901+128+21092637';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'формирование (208)', '06 03 10 55',
'(:208 5273 52739122 055 41326172 06 03 10 55 01/02: 240 00002771 1 10 55 8807 11111 СМИРНОВ:)'
FROM objects WHERE object_index = '52739122+055+41320900';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'формирование (208)', '06 03 10 55',
'(:208 5273 52739122 056 53618388 06 03 10 55 01/02: 240 00002771 1 10 55 8807 22222 КОЗЛОВ:)'
FROM objects WHERE object_index = '52739122+056+53618388';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'формирование (208)', '06 03 10 55',
'(:208 5273 52739122 057 32991002 06 03 10 55 01/02: 240 00002771 1 10 55 8807 33333 МОРОЗОВ:)'
FROM objects WHERE object_index = '52739122+057+32991002';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'отправление (200)', '19 04 16 30',
'(:200 1532 80015243 112 16371514 19 04 16 30 01/02 0: 240 00001378 1 16 00 7123 36400 СЕМЕНОВ:)'
FROM objects WHERE object_index = '80015243+112+16371514';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'готовность к отправлению (205)', '19 04 12 00',
'(:205 1532 54113398 009 11825172 19 04 12 00 01/02: 557 00009271 1 12 00 7123 36400 СЕМЕНОВ:)'
FROM objects WHERE object_index = '54113398+009+11825172';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'отправление (200)', '19 04 12 30',
'(:200 1532 54113398 009 11825172 19 04 12 30 01/02 0: 557 00009271 1 12 30 7123 36400 СЕМЕНОВ:)'
FROM objects WHERE object_index = '54113398+009+11825172';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'прибытие (201)', '19 04 15 00',
'(:201 1532 54113398 009 11825172 19 04 15 00 02/03 1: 240 00009271 1 13 00 7123 36400 СЕМЕНОВ:)'
FROM objects WHERE object_index = '54113398+009+11825172';

INSERT INTO operation_history (object_id, operation_type, operation_time, operation_data)
SELECT object_id, 'отправление (200)', '18 04 17 30',
'(:200 1908 58922220 019 21738153 18 04 17 30 02/03 0: 240 00006251 1 15 00 9302 82001 ФРОЛОВ:)'
FROM objects WHERE object_index = '58922220+019+21738153';

COMMIT;