# -*- coding: utf-8 -*-
"""
Created on Tue Mar  3 15:31:35 2026

@author: andre
"""

import sqlite3
import csv
from constants import DB_NAME
from datetime import datetime

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS transgas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS lpu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            transgas_id INTEGER NOT NULL,
            FOREIGN KEY (transgas_id) REFERENCES transgas(id)
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS kc (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            lpu_id INTEGER NOT NULL,
            FOREIGN KEY (lpu_id) REFERENCES lpu(id)
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kc_id INTEGER NOT NULL,
            assessment_date TEXT NOT NULL,
            year_commission INTEGER,
            t_plan REAL,
            t_available REAL,
            n_failures INTEGER,
            n_deviation INTEGER,
            p_anomaly_percent REAL,
            k_success INTEGER,
            k_total INTEGER,
            po1 REAL, po2 REAL, po3 REAL,
            kib1 REAL, kib2 REAL, kib3 REAL,
            res1 REAL, res2 REAL,
            q1 REAL, q2 REAL, q3 REAL, q4 REAL, q5 REAL, q6 REAL, q7 REAL,
            q_total REAL,
            comment TEXT,
            FOREIGN KEY (kc_id) REFERENCES kc(id)
        )
    ''')

    conn.commit()
    conn.close()

def get_transgas_list():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM transgas ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return rows

def get_lpu_list(transgas_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM lpu WHERE transgas_id=? ORDER BY name", (transgas_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def get_kc_list(lpu_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM kc WHERE lpu_id=? ORDER BY name", (lpu_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def get_assessment_history(kc_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        SELECT assessment_date, q1, q2, q3, q4, q5, q6, q7, q_total, comment
        FROM assessments
        WHERE kc_id = ?
        ORDER BY assessment_date DESC
    ''', (kc_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def get_last_assessment(kc_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        SELECT year_commission, t_plan, t_available, n_failures, n_deviation,
               p_anomaly_percent, k_success, k_total,
               po1, po2, po3, kib1, kib2, kib3, res1, res2, comment
        FROM assessments
        WHERE kc_id = ?
        ORDER BY assessment_date DESC
        LIMIT 1
    ''', (kc_id,))
    row = cur.fetchone()
    conn.close()
    return row


def save_assessment(kc_id, data, results, comment):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO assessments (
            kc_id, assessment_date,
            year_commission, t_plan, t_available, n_failures,
            n_deviation, p_anomaly_percent, k_success, k_total,
            po1, po2, po3, kib1, kib2, kib3, res1, res2,
            q1, q2, q3, q4, q5, q6, q7, q_total, comment
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        kc_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        data['year_commission'],
        data['t_plan'],
        data['t_available'],
        data['n_failures'],
        data['n_deviation'],
        data['p_anomaly_percent'],
        data['k_success'],
        data['k_total'],
        data['po1'], data['po2'], data['po3'],
        data['kib1'], data['kib2'], data['kib3'],
        data['res1'], data['res2'],
        results['q1'], results['q2'], results['q3'], results['q4'],
        results['q5'], results['q6'], results['q7'],
        results['q_total'],
        comment
    ))
    conn.commit()
    conn.close()

def import_structure_from_csv(csv_file, has_header=True):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    added = 0
    errors = []

    with open(csv_file, 'r', encoding='utf-8-sig') as f:
        sample = f.read(1024)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=',;')
            delimiter = dialect.delimiter
        except:
            delimiter = ','
        reader = csv.reader(f, delimiter=delimiter)

        if has_header:
            next(reader, None)

        for line_num, row in enumerate(reader, start=1 if not has_header else 2):
            if len(row) < 3:
                errors.append(f"Строка {line_num}: недостаточно колонок ({len(row)})")
                continue
            transgas_name = row[0].strip()
            lpu_name = row[1].strip()
            kc_name = row[2].strip()

            if not transgas_name or not lpu_name or not kc_name:
                errors.append(f"Строка {line_num}: пустое значение")
                continue

            try:
                cur.execute("SELECT id FROM transgas WHERE name = ?", (transgas_name,))
                tg_row = cur.fetchone()
                if tg_row:
                    tg_id = tg_row[0]
                else:
                    cur.execute("INSERT INTO transgas (name) VALUES (?)", (transgas_name,))
                    tg_id = cur.lastrowid

                cur.execute("SELECT id FROM lpu WHERE name = ? AND transgas_id = ?", (lpu_name, tg_id))
                lpu_row = cur.fetchone()
                if lpu_row:
                    lpu_id = lpu_row[0]
                else:
                    cur.execute("INSERT INTO lpu (name, transgas_id) VALUES (?, ?)", (lpu_name, tg_id))
                    lpu_id = cur.lastrowid

                cur.execute("SELECT id FROM kc WHERE name = ? AND lpu_id = ?", (kc_name, lpu_id))
                kc_row = cur.fetchone()
                if not kc_row:
                    cur.execute("INSERT INTO kc (name, lpu_id) VALUES (?, ?)", (kc_name, lpu_id))
                    added += 1
            except Exception as e:
                errors.append(f"Строка {line_num}: {e}")

    conn.commit()
    conn.close()
    return added, errors

def get_all_kc_last_assessment():
    """
    Возвращает для каждого КЦ последнюю оценку с названиями.
    Результат: список кортежей (kc_id, kc_name, lpu_name, transgas_name, last_date, q_total, comment)
    """
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    # Используем подзапрос для получения последней даты по каждому КЦ
    cur.execute('''
        SELECT 
            kc.id,
            kc.name,
            lpu.name,
            transgas.name,
            assessments.assessment_date,
            assessments.q_total,
            assessments.comment
        FROM kc
        JOIN lpu ON kc.lpu_id = lpu.id
        JOIN transgas ON lpu.transgas_id = transgas.id
        LEFT JOIN assessments ON kc.id = assessments.kc_id
        WHERE assessments.assessment_date = (
            SELECT MAX(assessment_date)
            FROM assessments a2
            WHERE a2.kc_id = kc.id
        ) OR assessments.assessment_date IS NULL
        ORDER BY transgas.name, lpu.name, kc.name
    ''')
    rows = cur.fetchall()
    conn.close()
    return rows



def init_automation_table():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS automation_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transgas_id INTEGER NOT NULL,
            lpu_id INTEGER,
            direction TEXT NOT NULL,
            system_type TEXT NOT NULL,
            level1 TEXT,
            level2 TEXT,
            level3 TEXT NOT NULL,
            value REAL NOT NULL,
            comment TEXT,
            year INTEGER,
            FOREIGN KEY (transgas_id) REFERENCES transgas(id),
            FOREIGN KEY (lpu_id) REFERENCES lpu(id)
        )
    ''')
    conn.commit()
    conn.close()

def save_automation_data(transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment=""):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO automation_data 
        (transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment))
    conn.commit()
    conn.close()

def get_automation_data(transgas_id=None, lpu_id=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    query = "SELECT * FROM automation_data WHERE 1=1"
    params = []
    if transgas_id is not None:
        query += " AND transgas_id = ?"
        params.append(transgas_id)
    if lpu_id is not None:
        query += " AND lpu_id = ?"
        params.append(lpu_id)
    elif lpu_id is None and transgas_id is not None:
        # Если явно запросили записи без ЛПУ
        query += " AND lpu_id IS NULL"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def get_automation_summary(transgas_id=None, lpu_id=None):
    """Агрегированные данные для сводки (пока заглушка, можно позже)."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    # Пример: сумма значений по system_type
    query = '''
        SELECT direction, system_type, level1, level2, level3, SUM(value) as total
        FROM automation_data
        WHERE 1=1
    '''
    params = []
    if transgas_id:
        query += " AND transgas_id = ?"
        params.append(transgas_id)
    if lpu_id:
        query += " AND lpu_id = ?"
        params.append(lpu_id)
    query += " GROUP BY direction, system_type, level1, level2, level3"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows





def upgrade_automation_table():
    """Добавляет колонку year, если её нет."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(automation_data)")
    columns = [col[1] for col in cur.fetchall()]
    if 'year' not in columns:
        cur.execute("ALTER TABLE automation_data ADD COLUMN year INTEGER")
        conn.commit()
    conn.close()



def save_automation_data(transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment="", year=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO automation_data 
        (transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment, year)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment, year))
    conn.commit()
    conn.close()

def update_automation_data(record_id, transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment, year=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        UPDATE automation_data
        SET transgas_id=?, lpu_id=?, direction=?, system_type=?, level1=?, level2=?, level3=?, value=?, comment=?, year=?
        WHERE id=?
    ''', (transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment, year, record_id))
    conn.commit()
    conn.close()

def find_automation_record(transgas_id, lpu_id, direction, system_type, level1, level2, level3, year=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        SELECT id FROM automation_data
        WHERE transgas_id = ? AND (lpu_id IS ? OR lpu_id = ?)
          AND direction = ? AND system_type = ?
          AND (level1 IS ? OR level1 = ?)
          AND (level2 IS ? OR level2 = ?)
          AND level3 = ? AND year = ?
    ''', (transgas_id, lpu_id, lpu_id, direction, system_type,
          level1, level1, level2, level2, level3, year))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

def upsert_automation_data(transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment="", year=None):
    record_id = find_automation_record(transgas_id, lpu_id, direction, system_type, level1, level2, level3, year)
    if record_id:
        update_automation_data(record_id, transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment, year)
    else:
        save_automation_data(transgas_id, lpu_id, direction, system_type, level1, level2, level3, value, comment, year)

def get_automation_data(transgas_id=None, lpu_id=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    # Явно перечисляем колонки, чтобы порядок был стабильным
    query = """
        SELECT id, transgas_id, lpu_id, direction, system_type, 
               level1, level2, level3, value, comment, year
        FROM automation_data
        WHERE 1=1
    """
    params = []
    if transgas_id is not None:
        query += " AND transgas_id = ?"
        params.append(transgas_id)
    if lpu_id is not None:
        query += " AND lpu_id = ?"
        params.append(lpu_id)
    elif lpu_id is None and transgas_id is not None:
        query += " AND lpu_id IS NULL"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ==================== Таблицы для формы ====================

def init_form_tables():
    """Создаёт таблицы indicators и form_data, если их нет."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id INTEGER,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            level TEXT,
            unit TEXT,
            sort_order INTEGER,
            direction TEXT,
            level_order INTEGER,   -- добавляем
            FOREIGN KEY (parent_id) REFERENCES indicators(id)
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS form_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transgas_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            indicator_id INTEGER NOT NULL,
            value REAL,
            comment TEXT,
            FOREIGN KEY (transgas_id) REFERENCES transgas(id),
            FOREIGN KEY (indicator_id) REFERENCES indicators(id),
            UNIQUE(transgas_id, year, indicator_id)
        )
    ''')

    conn.commit()
    conn.close()

def upgrade_indicators_table():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(indicators)")
    columns = [col[1] for col in cur.fetchall()]
    if 'level_order' not in columns:
        cur.execute("ALTER TABLE indicators ADD COLUMN level_order INTEGER")
        conn.commit()
    conn.close()


def add_indicator(parent_id, code, name, level, unit, sort_order=None, direction=None, level_order=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    try:
        cur.execute('''
            INSERT INTO indicators (parent_id, code, name, level, unit, sort_order, direction, level_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (parent_id, code, name, level, unit, sort_order, direction, level_order))
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        cur.execute("SELECT id FROM indicators WHERE code = ?", (code,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()
        
        
def populate_indicators_from_list(indicator_list):
    level_counter = {}
    for idx, item in enumerate(indicator_list):
        level = item.get('level')
        if level:
            if level not in level_counter:
                level_counter[level] = len(level_counter) + 1
            level_order = level_counter[level]
        else:
            level_order = None
        add_indicator(
            parent_id=item.get('parent_id'),
            code=item['code'],
            name=item['name'],
            level=level,
            unit=item.get('unit'),
            sort_order=idx + 1,
            direction=item.get('direction'),
            level_order=level_order
        )
        
def get_indicators(include_sections=False):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    query = """
        SELECT id, parent_id, code, name, level, unit, sort_order, direction
        FROM indicators
        WHERE 1=1
    """
    if not include_sections:
        query += " AND (level != 'Раздел' OR level IS NULL) AND code NOT LIKE 'SECTION_%'"
    query += " ORDER BY sort_order, name"
    cur.execute(query)
    rows = cur.fetchall()
    conn.close()
    return [dict(zip(['id','parent_id','code','name','level','unit','sort_order','direction'], row)) for row in rows]


def get_form_data(transgas_id, year):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        SELECT fd.indicator_id, i.name, i.unit, fd.value, fd.comment
        FROM form_data fd
        JOIN indicators i ON fd.indicator_id = i.id
        WHERE fd.transgas_id = ? AND fd.year = ?
        ORDER BY i.sort_order, i.name
    ''', (transgas_id, year))
    rows = cur.fetchall()
    conn.close()
    return rows   # список кортежей (indicator_id, name, unit, value, comment)

def upsert_form_data(transgas_id, year, indicator_id, value, comment):
    """Вставляет или обновляет запись для конкретного показателя."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO form_data (transgas_id, year, indicator_id, value, comment)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(transgas_id, year, indicator_id) DO UPDATE SET
            value = excluded.value,
            comment = excluded.comment
    ''', (transgas_id, year, indicator_id, value, comment))
    conn.commit()
    conn.close()

def delete_form_data(transgas_id, year):
    """Удаляет все данные для ДО и года (например, при перезаливке)."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("DELETE FROM form_data WHERE transgas_id = ? AND year = ?", (transgas_id, year))
    conn.commit()
    conn.close()

def get_available_years(transgas_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM form_data WHERE transgas_id = ? ORDER BY year DESC", (transgas_id,))
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]

def migrate_automation_to_form():
    """
    Переносит данные из automation_data в form_data.
    Предварительно необходимо наполнить indicators соответствиями.
    """
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    # Получаем все записи из automation_data (без lpu_id)
    cur.execute("SELECT transgas_id, direction, system_type, level1, level2, level3, value, comment, year FROM automation_data WHERE lpu_id IS NULL")
    rows = cur.fetchall()
    
    # Для каждой записи нужно найти indicator_id.
    # Сделаем временный словарь соответствий на основе (system_type, level1, level2, level3) -> indicator_code
    # Это упрощённая логика; на практике нужно сопоставить с заранее созданными показателями.
    # Здесь пока пропустим, так как данные могут отсутствовать.
    conn.close()
    print("Миграция не реализована автоматически – создайте показатели вручную.")
    
    
def get_available_years_for_all_do():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM form_data ORDER BY year")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


def populate_indicator_hierarchy():
    """
    Создаёт узлы разделов (SECTION_*) и проставляет parent_id для существующих показателей.
    Выполняется один раз при старте, если parent_id ещё не заполнены.
    """
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    
    # Проверяем, есть ли уже заполненные parent_id
    cur.execute("SELECT COUNT(*) FROM indicators WHERE parent_id IS NOT NULL")
    count = cur.fetchone()[0]
    if count > 0:
        conn.close()
        return  # уже заполнено
    
    # Словарь для хранения id созданных разделов
    section_ids = {}
    
    # Получаем уникальные уровни (level) из существующих показателей
    cur.execute("SELECT DISTINCT level FROM indicators WHERE level IS NOT NULL AND level != ''")
    levels = [row[0] for row in cur.fetchall()]
    
    # Для каждого уровня создаём узел-раздел
    for level in levels:
        section_code = f"SECTION_{level}"
        cur.execute("SELECT id FROM indicators WHERE code = ?", (section_code,))
        row = cur.fetchone()
        if row:
            section_ids[level] = row[0]
        else:
            cur.execute('''
                INSERT INTO indicators (parent_id, code, name, level, unit, sort_order)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (None, section_code, level, "Раздел", "", 0))
            section_ids[level] = cur.lastrowid
    
    # Теперь для каждого показателя с level, отличным от "Раздел", устанавливаем parent_id
    for level, sec_id in section_ids.items():
        cur.execute('''
            UPDATE indicators
            SET parent_id = ?
            WHERE level = ? AND code NOT LIKE 'SECTION_%'
        ''', (sec_id, level))
    
    conn.commit()
    conn.close()
    
    
def get_sunburst_data(transgas_id, year):
    """
    Возвращает список словарей для sunburst:
        id, parent, label, value
    где value для листьев — значение из form_data, для внутренних узлов — сумма значений потомков.
    """
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    
    cur.execute('''
        SELECT i.id, i.parent_id, i.name, i.code, COALESCE(fd.value, 0.0) as value
        FROM indicators i
        LEFT JOIN form_data fd ON i.id = fd.indicator_id AND fd.transgas_id = ? AND fd.year = ?
    ''', (transgas_id, year))
    rows = cur.fetchall()
    conn.close()
    
    nodes = {}
    for row in rows:
        node_id, parent_id, name, code, value = row
        nodes[node_id] = {
            "id": node_id,
            "parent": parent_id if parent_id else "",
            "name": name,
            "code": code,
            "value": value,
            "children": []
        }
    
    # Добавляем корневой узел
    root_id = -1
    if root_id not in nodes:
        nodes[root_id] = {
            "id": root_id,
            "parent": "",
            "name": "Все показатели",
            "code": "ROOT",
            "value": 0.0,
            "children": []
        }
        for node in nodes.values():
            if node["parent"] == "" and node["id"] != root_id:
                node["parent"] = root_id
                nodes[root_id]["children"].append(node["id"])
    
    # Строим связи children
    for node in nodes.values():
        parent = node["parent"]
        if parent in nodes and parent != node["id"]:
            nodes[parent]["children"].append(node["id"])
    
    # Агрегация значений снизу вверх
    def aggregate(node_id):
        node = nodes[node_id]
        if not node["children"]:
            return node["value"]
        total = 0.0
        for child_id in node["children"]:
            total += aggregate(child_id)
        node["value"] = total
        return total
    
    aggregate(root_id)
    
    result = []
    for node_id, node in nodes.items():
        result.append({
            "id": node_id,
            "parent": node["parent"],
            "label": node["name"],
            "value": node["value"]
        })
    return result
    
