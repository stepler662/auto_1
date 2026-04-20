# -*- coding: utf-8 -*-
"""
Created on Tue Mar  3 15:32:14 2026

@author: andre
"""
from constants import NORMATIVES

# Словарь для перевода ключей в русские названия
RUS_NAMES = {
    'year_commission': 'Год ввода',
    't_plan': 'Плановое время (ч)',
    't_available': 'Доступное время (ч)',
    'n_failures': 'Количество отказов',
    'n_deviation': 'Количество отклонений',
    'p_anomaly_percent': 'Доля аномалий (%)',
    'k_success': 'Успешных команд',
    'k_total': 'Всего команд',
    'po1': 'ПО (ОС)',
    'po2': 'ПО (SCADA)',
    'po3': 'ПО (обновления)',
    'kib1': 'Кибер (сегментация)',
    'kib2': 'Кибер (средства защиты)',
    'kib3': 'Кибер (обновления безопасности)',
    'res1': 'Ресурс (ЗИП)',
    'res2': 'Ресурс (доступность)'
}

def compute_indicators(inputs, normatives=None):
    if normatives is None:
        normatives = NORMATIVES
    norm = normatives
    q1 = max(0.0, 1.0 - inputs['n_deviation'] / norm['N_dop'])
    q2 = inputs['t_available'] / inputs['t_plan'] if inputs['t_plan'] > 0 else 0.0
    p_anom = inputs['p_anomaly_percent'] / 100.0
    q3 = max(0.0, 1.0 - p_anom / norm['P_dop'])
    error_rate = 1.0 - inputs['k_success'] / inputs['k_total'] if inputs['k_total'] > 0 else 1.0
    q4 = max(0.0, 1.0 - error_rate / norm['E_dop'])
    q5 = 1.0 - (inputs['po1'] + inputs['po2'] + inputs['po3']) / 3.0
    q6 = 1.0 - (inputs['kib1'] + inputs['kib2'] + inputs['kib3']) / 3.0
    q7 = 1.0 - (inputs['res1'] + inputs['res2']) / 2.0

    q_total = (
        norm['weight_Q1'] * q1 +
        norm['weight_Q2'] * q2 +
        norm['weight_Q3'] * q3 +
        norm['weight_Q4'] * q4 +
        norm['weight_Q5'] * q5 +
        norm['weight_Q6'] * q6 +
        norm['weight_Q7'] * q7
    )

    results = {
        'q1': round(q1, 4),
        'q2': round(q2, 4),
        'q3': round(q3, 4),
        'q4': round(q4, 4),
        'q5': round(q5, 4),
        'q6': round(q6, 4),
        'q7': round(q7, 4),
        'q_total': round(q_total, 4)
    }
    return results

def generate_detailed_report(inputs, results, normatives=None):
    """Возвращает строку с подробным расчётом на русском языке."""
    if normatives is None:
        normatives = NORMATIVES
    norm = normatives
    lines = []
    lines.append("="*60)
    lines.append("            ДЕТАЛЬНЫЙ РАСЧЁТ ПОКАЗАТЕЛЕЙ")
    lines.append("="*60)

    lines.append("\n📋 Исходные данные:")
    for key, value in inputs.items():
        rus = RUS_NAMES.get(key, key)
        lines.append(f"   {rus}: {value}")

    lines.append("\n⚙️ Нормативы:")
    lines.append(f"   Допустимое число отклонений (N_доп): {norm['N_dop']}")
    lines.append(f"   Допустимая доля аномалий (P_доп): {norm['P_dop']}")
    lines.append(f"   Допустимая доля ошибок (E_доп): {norm['E_dop']}")

    lines.append("\n📊 Показатели:")

    # Q1
    q1_raw = 1.0 - inputs['n_deviation'] / norm['N_dop']
    q1 = max(0.0, q1_raw)
    lines.append(f"\n▶ Q1 – Устойчивость (отклонения)")
    lines.append(f"   Формула: Q1 = max(0, 1 - (Отклонения / N_доп))")
    lines.append(f"   Расчёт: 1 - ({inputs['n_deviation']} / {norm['N_dop']}) = {q1_raw:.4f}")
    if q1_raw < 0:
        lines.append(f"   (отрицательное значение заменено на 0)")
    lines.append(f"   Результат: Q1 = {q1:.4f}")

    # Q2
    q2 = inputs['t_available'] / inputs['t_plan'] if inputs['t_plan']>0 else 0
    lines.append(f"\n▶ Q2 – Надёжность (доступность)")
    lines.append(f"   Формула: Q2 = Доступное время / Плановое время")
    lines.append(f"   Расчёт: {inputs['t_available']} / {inputs['t_plan']} = {q2:.4f}")
    lines.append(f"   Результат: Q2 = {q2:.4f}")

    # Q3
    p_anom = inputs['p_anomaly_percent'] / 100.0
    q3_raw = 1.0 - p_anom / norm['P_dop']
    q3 = max(0.0, q3_raw)
    lines.append(f"\n▶ Q3 – Качество измерений (аномалии)")
    lines.append(f"   Формула: Q3 = max(0, 1 - (Аномалии_в_долях / P_доп))")
    lines.append(f"   Аномалии в долях: {inputs['p_anomaly_percent']}% → {p_anom:.4f}")
    lines.append(f"   Расчёт: 1 - ({p_anom:.4f} / {norm['P_dop']}) = {q3_raw:.4f}")
    if q3_raw < 0:
        lines.append(f"   (отрицательное значение заменено на 0)")
    lines.append(f"   Результат: Q3 = {q3:.4f}")

    # Q4
    error_rate = 1.0 - inputs['k_success'] / inputs['k_total'] if inputs['k_total']>0 else 1.0
    q4_raw = 1.0 - error_rate / norm['E_dop']
    q4 = max(0.0, q4_raw)
    lines.append(f"\n▶ Q4 – Качество заданий (ошибки)")
    lines.append(f"   Формула: Q4 = max(0, 1 - (Доля_ошибок / E_доп))")
    lines.append(f"   Доля ошибок = 1 - (Успешных / Всего) = 1 - ({inputs['k_success']}/{inputs['k_total']}) = {error_rate:.4f}")
    lines.append(f"   Расчёт: 1 - ({error_rate:.4f} / {norm['E_dop']}) = {q4_raw:.4f}")
    if q4_raw < 0:
        lines.append(f"   (отрицательное значение заменено на 0)")
    lines.append(f"   Результат: Q4 = {q4:.4f}")

    # Q5
    q5 = 1.0 - (inputs['po1'] + inputs['po2'] + inputs['po3']) / 3.0
    lines.append(f"\n▶ Q5 – Программное обеспечение")
    lines.append(f"   Формула: Q5 = 1 - (po1+po2+po3)/3")
    lines.append(f"   Расчёт: 1 - ({inputs['po1']}+{inputs['po2']}+{inputs['po3']})/3 = {q5:.4f}")
    lines.append(f"   Результат: Q5 = {q5:.4f}")

    # Q6
    q6 = 1.0 - (inputs['kib1'] + inputs['kib2'] + inputs['kib3']) / 3.0
    lines.append(f"\n▶ Q6 – Кибербезопасность")
    lines.append(f"   Формула: Q6 = 1 - (kib1+kib2+kib3)/3")
    lines.append(f"   Расчёт: 1 - ({inputs['kib1']}+{inputs['kib2']}+{inputs['kib3']})/3 = {q6:.4f}")
    lines.append(f"   Результат: Q6 = {q6:.4f}")

    # Q7
    q7 = 1.0 - (inputs['res1'] + inputs['res2']) / 2.0
    lines.append(f"\n▶ Q7 – Ресурсное обеспечение")
    lines.append(f"   Формула: Q7 = 1 - (res1+res2)/2")
    lines.append(f"   Расчёт: 1 - ({inputs['res1']}+{inputs['res2']})/2 = {q7:.4f}")
    lines.append(f"   Результат: Q7 = {q7:.4f}")

    lines.append("\n🔢 Итоговый индекс Q_total:")
    lines.append(f"   Формула: взвешенная сумма:")
    lines.append(f"     Q_total = {norm['weight_Q1']}*Q1 + {norm['weight_Q2']}*Q2 + {norm['weight_Q3']}*Q3 +")
    lines.append(f"               {norm['weight_Q4']}*Q4 + {norm['weight_Q5']}*Q5 + {norm['weight_Q6']}*Q6 + {norm['weight_Q7']}*Q7")
    lines.append(f"   Подстановка:")
    lines.append(f"     {norm['weight_Q1']}*{results['q1']} + {norm['weight_Q2']}*{results['q2']} + {norm['weight_Q3']}*{results['q3']} +")
    lines.append(f"     {norm['weight_Q4']}*{results['q4']} + {norm['weight_Q5']}*{results['q5']} + {norm['weight_Q6']}*{results['q6']} + {norm['weight_Q7']}*{results['q7']}")
    q_total_calc = (norm['weight_Q1']*results['q1'] + norm['weight_Q2']*results['q2'] +
                   norm['weight_Q3']*results['q3'] + norm['weight_Q4']*results['q4'] +
                   norm['weight_Q5']*results['q5'] + norm['weight_Q6']*results['q6'] +
                   norm['weight_Q7']*results['q7'])
    lines.append(f"   = {q_total_calc:.4f}")
    lines.append(f"\n✅ Итог: Q_total = {results['q_total']}")

    # Добавим интерпретацию
    if results['q_total'] >= norm['green_threshold']:
        state = "Хорошее"
    elif results['q_total'] >= norm['red_threshold']:
        state = "Удовлетворительное"
    else:
        state = "Критическое"
    lines.append(f"\n🌟 Состояние КЦ: {state}")

    lines.append("\n" + "="*60)
    return "\n".join(lines)