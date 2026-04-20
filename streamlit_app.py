#streamlit run streamlit_app.py
import streamlit as st
import pandas as pd
import tempfile
import csv
import os
import plotly.graph_objects as go
from datetime import datetime
import sqlite3
from constants import DB_NAME

# Импорт модулей проекта
import database as db
import calculation as calc
import constants
from constants import NORMATIVES

# Проверка наличия matplotlib для графиков
try:
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

# ----------------------------- Инициализация базы данных -----------------------------
db.init_db()
db.init_automation_table()
db.upgrade_automation_table()   # <-- новая таблица
db.populate_indicator_hierarchy()   
# Инициализация таблиц формы, если их нет
db.init_form_tables()
# Если indicators пуста, заполним из списка
# Заполняем indicators, если пусто
if not db.get_indicators():
    try:
        from form_indicators import FORM_INDICATORS
        db.populate_indicators_from_list(FORM_INDICATORS)
        st.success("Загружены показатели из form_indicators.py")
    except ImportError:
        st.error("Файл form_indicators.py не найден. Показатели не загружены.")
    except Exception as e:
        st.error(f"Ошибка загрузки показателей: {e}")
db.upgrade_indicators_table()     

# ----------------------------- Настройка страницы -----------------------------
st.set_page_config(
    page_title="Оценка деградации АСУ ТП КЦ",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ----------------------------- Инициализация session_state -----------------------------
if "step" not in st.session_state:
    st.session_state.step = "input"
if "current_transgas_id" not in st.session_state:
    st.session_state.current_transgas_id = None
if "current_lpu_id" not in st.session_state:
    st.session_state.current_lpu_id = None
if "current_kc_id" not in st.session_state:
    st.session_state.current_kc_id = None
if "last_input_data" not in st.session_state:
    st.session_state.last_input_data = None
if "last_results" not in st.session_state:
    st.session_state.last_results = None
if "transgas_dict" not in st.session_state:
    st.session_state.transgas_dict = {}
if "lpu_dict" not in st.session_state:
    st.session_state.lpu_dict = {}
if "kc_dict" not in st.session_state:
    st.session_state.kc_dict = {}
if "lpu_options" not in st.session_state:
    st.session_state.lpu_options = []
if "kc_options" not in st.session_state:
    st.session_state.kc_options = []
if "import_mode" not in st.session_state:
    st.session_state.import_mode = False
if "import_has_header" not in st.session_state:
    st.session_state.import_has_header = True
if "selected_transgas" not in st.session_state:
    st.session_state.selected_transgas = None
if "selected_lpu" not in st.session_state:
    st.session_state.selected_lpu = None
if "selected_kc" not in st.session_state:
    st.session_state.selected_kc = None

# Загружаем списки объектов из БД при каждом запуске
transgas_list = db.get_transgas_list()
st.session_state.transgas_list = transgas_list
st.session_state.transgas_dict = {name: id for id, name in transgas_list}
st.session_state.transgas_dict_rev = {id_: name for name, id_ in st.session_state.transgas_dict.items()}

# ----------------------------- Заголовок -----------------------------
st.title("Оценка состояния систем автоматизации")

# ----------------------------- Вкладки -----------------------------
tabs = st.tabs([
    "тест1", #"📝 Ввод данных",
    "тест2", #"📋 Детали расчёта",
    "тест3", #"📊 Графики",
    "тест4", #"📜 История",
    "тест5", #"📈 Сводка по КЦ",
    "тест6", #"⚙️ Настройки",
    "🏭 Данные автоматизации",
    "🌐 Иерархия автоматизации",
    "📊 Расширенная аналитика",
    "📋 Форма отчёта",
    "📈 Аналитика формы",
    "🌞 Sunburst по объектам",
    "📊 Диаграммы по типам объектов",
    " Лепестковые диаграммы (радар)",
    "🗑️ Управление данными"
])
# ==================== Вкладка 0: Ввод данных ====================
with tabs[0]:
    st.header("Выбор объекта")
    # --- ДО ---
    transgas_names = list(st.session_state.transgas_dict.keys())
    current_transgas = st.session_state.get("transgas_selector", None)
    if current_transgas not in transgas_names:
        current_transgas = None

    selected_transgas = st.selectbox(
        "ДО",
        options=transgas_names,
        index=None if current_transgas is None else transgas_names.index(current_transgas),
        key="transgas_selector",
        placeholder="Выберите ДО"
    )

    current_transgas_id = st.session_state.transgas_dict.get(selected_transgas) if selected_transgas else None
    st.session_state.current_transgas_id = current_transgas_id

    # --- ЛПУ ---
    lpu_options = []
    lpu_dict = {}
    if current_transgas_id:
        lpu_list = db.get_lpu_list(current_transgas_id)
        lpu_options = [name for _, name in lpu_list]
        lpu_dict = {name: id for id, name in lpu_list}

    current_lpu = st.session_state.get("lpu_selector", None)
    if current_lpu not in lpu_options:
        current_lpu = None

    selected_lpu = st.selectbox(
        "ЛПУ",
        options=lpu_options,
        index=None if current_lpu is None else lpu_options.index(current_lpu),
        key="lpu_selector",
        placeholder="Выберите ЛПУ" if lpu_options else "Нет доступных ЛПУ",
        disabled=not lpu_options
    )

    current_lpu_id = lpu_dict.get(selected_lpu) if selected_lpu else None
    st.session_state.current_lpu_id = current_lpu_id

    # --- КЦ ---
    kc_options = []
    kc_dict = {}
    if current_lpu_id:
        kc_list = db.get_kc_list(current_lpu_id)
        kc_options = [name for _, name in kc_list]
        kc_dict = {name: id for id, name in kc_list}

    current_kc = st.session_state.get("kc_selector", None)
    if current_kc not in kc_options:
        current_kc = None

    selected_kc = st.selectbox(
        "КЦ",
        options=kc_options,
        index=None if current_kc is None else kc_options.index(current_kc),
        key="kc_selector",
        placeholder="Выберите КЦ" if kc_options else "Нет доступных КЦ",
        disabled=not kc_options
    )

    current_kc_id = kc_dict.get(selected_kc) if selected_kc else None
    st.session_state.current_kc_id = current_kc_id

    if current_kc_id and st.session_state.get("last_kc_id") != current_kc_id:
        st.session_state.last_kc_id = current_kc_id
        last = db.get_last_assessment(current_kc_id)
        if last:
            fields = ['year_commission', 't_plan', 't_available', 'n_failures',
                      'n_deviation', 'p_anomaly_percent', 'k_success', 'k_total',
                      'po1', 'po2', 'po3', 'kib1', 'kib2', 'kib3', 'res1', 'res2']
            for i, key in enumerate(fields):
                st.session_state[f"input_{key}"] = last[i]
            st.session_state.input_comment = last[-1] if last[-1] else ""
        else:
            fields = ['year_commission', 't_plan', 't_available', 'n_failures',
                      'n_deviation', 'p_anomaly_percent', 'k_success', 'k_total',
                      'po1', 'po2', 'po3', 'kib1', 'kib2', 'kib3', 'res1', 'res2']
            for key in fields:
                if f"input_{key}" in st.session_state:
                    del st.session_state[f"input_{key}"]
            st.session_state.input_comment = ""

    st.divider()

    # ----------------------------- Поля ввода параметров -----------------------------
    st.header("Параметры оценки")

    tooltips = {
        'year_commission': "Год ввода в эксплуатацию (целое число)",
        't_plan': "Плановое время работы за год (часы)",
        't_available': "Фактическое время доступности (часы, не больше планового)",
        'n_failures': "Количество отказов",
        'n_deviation': "Количество отклонений параметров",
        'p_anomaly_percent': "Доля аномальных измерений (в %)",
        'k_success': "Количество успешных команд",
        'k_total': "Общее количество команд",
        'po1': "0 — современная ОС, 1 — неподдерживаемая",
        'po2': "0 — актуальная SCADA, 1 — снята с поддержки",
        'po3': "0 — регулярные обновления, 1 — обновлений нет",
        'kib1': "0 — сегментация есть, 1 — плоская сеть",
        'kib2': "0 — спец. средства защиты, 1 — отсутствуют",
        'kib3': "0 — регламентные обновления, 1 — не устанавливаются",
        'res1': "0 — полный ЗИП, 1 — ЗИП отсутствует",
        'res2': "0 — все компоненты доступны, 1 — найти невозможно"
    }

    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("Основные")
        year = st.number_input("Год ввода в эксплуатацию", min_value=1900, max_value=2100, step=1,
                                key="input_year_commission", help=tooltips['year_commission'])
        t_plan = st.number_input("Плановое время работы за год (ч)", min_value=0.0, step=1.0,
                                 key="input_t_plan", help=tooltips['t_plan'])
        t_available = st.number_input("Фактическое время доступности (ч)", min_value=0.0, step=1.0,
                                      key="input_t_available", help=tooltips['t_available'])
        n_failures = st.number_input("Количество отказов", min_value=0, step=1,
                                     key="input_n_failures", help=tooltips['n_failures'])
        n_deviation = st.number_input("Количество отклонений", min_value=0, step=1,
                                      key="input_n_deviation", help=tooltips['n_deviation'])

    with col2:
        st.subheader("Измерения и команды")
        p_anomaly = st.number_input("Доля аномальных измерений (%)", min_value=0.0, max_value=100.0, step=0.1,
                                    key="input_p_anomaly_percent", help=tooltips['p_anomaly_percent'])
        k_success = st.number_input("Количество успешных команд", min_value=0, step=1,
                                    key="input_k_success", help=tooltips['k_success'])
        k_total = st.number_input("Общее количество команд", min_value=0, step=1,
                                  key="input_k_total", help=tooltips['k_total'])

        st.subheader("Балльные оценки (0 — отлично, 1 — худшее)")
        po1 = st.slider("ПО (статус ОС)", 0.0, 1.0, step=0.1, key="input_po1", help=tooltips['po1'])
        po2 = st.slider("ПО (статус SCADA)", 0.0, 1.0, step=0.1, key="input_po2", help=tooltips['po2'])
        po3 = st.slider("ПО (обновления)", 0.0, 1.0, step=0.1, key="input_po3", help=tooltips['po3'])

    with col3:
        st.subheader("Кибербезопасность")
        kib1 = st.slider("Кибер (сегментация сети)", 0.0, 1.0, step=0.1, key="input_kib1", help=tooltips['kib1'])
        kib2 = st.slider("Кибер (средства защиты)", 0.0, 1.0, step=0.1, key="input_kib2", help=tooltips['kib2'])
        kib3 = st.slider("Кибер (обновления безопасности)", 0.0, 1.0, step=0.1, key="input_kib3", help=tooltips['kib3'])

        st.subheader("Ресурсное обеспечение")
        res1 = st.slider("Ресурс (достаточность ЗИП)", 0.0, 1.0, step=0.1, key="input_res1", help=tooltips['res1'])
        res2 = st.slider("Ресурс (доступность компонентов)", 0.0, 1.0, step=0.1, key="input_res2", help=tooltips['res2'])

    st.divider()

    comment = st.text_input("Комментарий", key="input_comment")

    col_btn1, col_btn2, col_btn3, col_btn4, col_btn5 = st.columns(5)
    with col_btn1:
        calc_clicked = st.button("🧮 Рассчитать", use_container_width=True)
    with col_btn2:
        save_clicked = st.button("💾 Сохранить в БД", use_container_width=True)
    with col_btn3:
        clear_clicked = st.button("🔄 Очистить поля", use_container_width=True)
    with col_btn4:
        if st.button("📂 Загрузить CSV (структура)", use_container_width=True):
            st.session_state.import_mode = True
            st.rerun()
    with col_btn5:
        export_calc_clicked = st.button("📤 Экспорт расчёта", use_container_width=True)

    if st.session_state.import_mode:
        st.divider()
        st.subheader("Импорт структуры из CSV")
        uploaded_file = st.file_uploader(
            "Выберите CSV-файл с иерархией (ДО,ЛПУ,КЦ)",
            type=['csv'],
            key="import_uploader"
        )
        has_header = st.radio(
            "Первая строка содержит заголовки?",
            ("Да", "Нет"),
            index=0 if st.session_state.import_has_header else 1,
            key="import_header_radio"
        )
        st.session_state.import_has_header = (has_header == "Да")

        col_imp1, col_imp2 = st.columns(2)
        with col_imp1:
            if st.button("✅ Выполнить импорт", use_container_width=True):
                if uploaded_file is not None:
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp:
                        tmp.write(uploaded_file.getvalue())
                        tmp_path = tmp.name
                    added, errors = db.import_structure_from_csv(tmp_path, st.session_state.import_has_header)
                    os.unlink(tmp_path)
                    if errors:
                        st.error(f"Ошибки при импорте ({len(errors)}):\n" + "\n".join(errors[:10]))
                    st.success(f"Импорт завершён. Добавлено КЦ: {added}")

                    transgas_list = db.get_transgas_list()
                    st.session_state.transgas_list = transgas_list
                    st.session_state.transgas_dict = {name: id for id, name in transgas_list}
                    st.session_state.selected_transgas = None
                    st.session_state.selected_lpu = None
                    st.session_state.selected_kc = None
                    st.session_state.current_transgas_id = None
                    st.session_state.current_lpu_id = None
                    st.session_state.current_kc_id = None
                    st.session_state.lpu_options = []
                    st.session_state.kc_options = []
                    st.session_state.import_mode = False
                    st.rerun()
                else:
                    st.warning("Файл не выбран")
        with col_imp2:
            if st.button("❌ Отмена", use_container_width=True):
                st.session_state.import_mode = False
                st.rerun()

    if clear_clicked:
        for key in ['year_commission', 't_plan', 't_available', 'n_failures', 'n_deviation',
                    'p_anomaly_percent', 'k_success', 'k_total', 'po1', 'po2', 'po3',
                    'kib1', 'kib2', 'kib3', 'res1', 'res2']:
            if f"input_{key}" in st.session_state:
                del st.session_state[f"input_{key}"]
        if "input_comment" in st.session_state:
            del st.session_state["input_comment"]
        st.session_state.last_results = None
        st.session_state.last_input_data = None
        st.rerun()

    def get_input_data():
        data = {}
        try:
            data['year_commission'] = int(st.session_state.input_year_commission)
            data['t_plan'] = float(st.session_state.input_t_plan)
            data['t_available'] = float(st.session_state.input_t_available)
            data['n_failures'] = int(st.session_state.input_n_failures)
            data['n_deviation'] = int(st.session_state.input_n_deviation)
            data['p_anomaly_percent'] = float(st.session_state.input_p_anomaly_percent)
            data['k_success'] = int(st.session_state.input_k_success)
            data['k_total'] = int(st.session_state.input_k_total)
            data['po1'] = float(st.session_state.input_po1)
            data['po2'] = float(st.session_state.input_po2)
            data['po3'] = float(st.session_state.input_po3)
            data['kib1'] = float(st.session_state.input_kib1)
            data['kib2'] = float(st.session_state.input_kib2)
            data['kib3'] = float(st.session_state.input_kib3)
            data['res1'] = float(st.session_state.input_res1)
            data['res2'] = float(st.session_state.input_res2)
        except KeyError as e:
            st.error(f"Не все поля заполнены: {e}")
            return None
        if data['t_available'] > data['t_plan']:
            st.error("Доступное время не может быть больше планового")
            return None
        if data['k_success'] > data['k_total']:
            st.error("Успешных команд не может быть больше общего количества")
            return None
        for key in ['po1','po2','po3','kib1','kib2','kib3','res1','res2']:
            if not (0.0 <= data[key] <= 1.0):
                st.error(f"Значение {key} должно быть от 0 до 1")
                return None
        return data

    if calc_clicked:
        if st.session_state.current_kc_id is None:
            st.warning("Выберите КЦ")
        else:
            data = get_input_data()
            if data:
                norm = st.session_state.get("normatives", NORMATIVES)
                results = calc.compute_indicators(data, norm)
                st.session_state.last_input_data = data
                st.session_state.last_results = results
                st.success("Расчёт выполнен")
                st.rerun()

    if save_clicked:
        if st.session_state.last_results is None:
            st.warning("Сначала выполните расчёт")
        elif st.session_state.current_kc_id is None:
            st.warning("Не выбран КЦ")
        else:
            comment = st.session_state.input_comment
            db.save_assessment(
                kc_id=st.session_state.current_kc_id,
                data=st.session_state.last_input_data,
                results=st.session_state.last_results,
                comment=comment
            )
            st.success("Оценка сохранена в базе данных")

    if export_calc_clicked:
        if st.session_state.last_results is None:
            st.warning("Сначала выполните расчёт")
        else:
            data = st.session_state.last_input_data
            results = st.session_state.last_results
            comment = st.session_state.input_comment
            output = []
            output.append(["Параметр", "Значение"])
            for key, value in data.items():
                output.append([calc.RUS_NAMES.get(key, key), value])
            output.append([])
            output.append(["Показатель", "Значение"])
            output.append(["Q1 (устойчивость)", results['q1']])
            output.append(["Q2 (надёжность)", results['q2']])
            output.append(["Q3 (измерения)", results['q3']])
            output.append(["Q4 (задания)", results['q4']])
            output.append(["Q5 (ПО)", results['q5']])
            output.append(["Q6 (кибер)", results['q6']])
            output.append(["Q7 (ресурс)", results['q7']])
            output.append(["Q_total", results['q_total']])
            output.append([])
            output.append(["Комментарий", comment])

            csv_string = ""
            for row in output:
                csv_string += ",".join(str(x) for x in row) + "\n"

            st.download_button(
                label="Скачать CSV",
                data=csv_string,
                file_name=f"calculation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

    if st.session_state.last_results:
        st.divider()
        st.header("Результаты расчёта")

        res = st.session_state.last_results
        q_total = res['q_total']

        if q_total >= NORMATIVES['green_threshold']:
            state = "Хорошее"
            color = "green"
        elif q_total >= NORMATIVES['red_threshold']:
            state = "Удовлетворительное"
            color = "orange"
        else:
            state = "Критическое"
            color = "red"

        colr1, colr2, colr3, colr4 = st.columns(4)
        with colr1:
            st.metric("Q1 (устойчивость)", f"{res['q1']:.4f}")
            st.metric("Q2 (надёжность)", f"{res['q2']:.4f}")
        with colr2:
            st.metric("Q3 (измерения)", f"{res['q3']:.4f}")
            st.metric("Q4 (задания)", f"{res['q4']:.4f}")
        with colr3:
            st.metric("Q5 (ПО)", f"{res['q5']:.4f}")
            st.metric("Q6 (кибер)", f"{res['q6']:.4f}")
        with colr4:
            st.metric("Q7 (ресурс)", f"{res['q7']:.4f}")
            st.metric("Q_total", f"{res['q_total']:.4f}")

        st.markdown(f"**Состояние КЦ:** :{color}[{state}] ●", unsafe_allow_html=True)

# ==================== Вкладка 1: Детали расчёта ====================
with tabs[1]:
    st.header("Детальный отчёт")
    if st.session_state.last_results and st.session_state.last_input_data:
        norm = st.session_state.get("normatives", NORMATIVES)
        report = calc.generate_detailed_report(
            st.session_state.last_input_data,
            st.session_state.last_results,
            norm
        )
        st.text_area("Подробный расчёт", report, height=600)
    else:
        st.info("Сначала выполните расчёт на вкладке 'Ввод данных'")

# ==================== Вкладка 2: Графики ====================
with tabs[2]:
    st.header("Визуализация показателей")
    
    if st.session_state.current_kc_id and st.session_state.last_results:
        transgas_name = st.session_state.get("transgas_selector", "?")
        lpu_name = st.session_state.get("lpu_selector", "?")
        kc_name = st.session_state.get("kc_selector", "?")
        st.caption(f"Объект: {transgas_name} → {lpu_name} → {kc_name}")
        
    if st.session_state.last_results is None:
        st.info("Нет данных для отображения. Выполните расчёт.")
    else:
        try:
            import plotly.graph_objects as go
            from plotly.subplots import make_subplots
        except ImportError:
            st.error("Библиотека plotly не установлена. Установите: pip install plotly")
            st.stop()

        res = st.session_state.last_results
        norm = st.session_state.get("normatives", NORMATIVES)

        col_left, col_right = st.columns(2)

        with col_left:
            categories = ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7']
            values = [res['q1'], res['q2'], res['q3'], res['q4'], res['q5'], res['q6'], res['q7']]
            colors = []
            for v in values:
                if v >= norm['green_threshold']:
                    colors.append('green')
                elif v < norm['red_threshold']:
                    colors.append('red')
                else:
                    colors.append('orange')
            fig_bar = go.Figure(data=[go.Bar(x=categories, y=values, marker_color=colors)])
            fig_bar.update_layout(
                title='Показатели Q1–Q7',
                yaxis=dict(range=[0, 1], title='Значение'),
                xaxis_title='Показатель',
                showlegend=False
            )
            fig_bar.update_traces(texttemplate='%{y:.3f}', textposition='outside')
            st.plotly_chart(fig_bar, width='stretch')

        with col_right:
            weights = [norm['weight_Q1'], norm['weight_Q2'], norm['weight_Q3'],
                       norm['weight_Q4'], norm['weight_Q5'], norm['weight_Q6'],
                       norm['weight_Q7']]
            contribution = [values[i] * weights[i] for i in range(7)]
            fig_pie = go.Figure(data=[go.Pie(labels=categories, values=contribution, hole=0.3)])
            fig_pie.update_layout(title='Вклад показателей в Q_total')
            st.plotly_chart(fig_pie, width='stretch')

# ==================== Вкладка 3: История ====================
with tabs[3]:
    st.header("История оценок")
    if st.session_state.current_kc_id is None:
        st.warning("Выберите КЦ на вкладке 'Ввод данных'")
    else:
        transgas_name = st.session_state.get("transgas_selector", "?")
        lpu_name = st.session_state.get("lpu_selector", "?")
        kc_name = st.session_state.get("kc_selector", "?")
        st.markdown(f"**Объект:** {transgas_name} → {lpu_name} → {kc_name}")

        if st.button("🔄 Обновить историю"):
            st.rerun()

        history = db.get_assessment_history(st.session_state.current_kc_id)
        if history:
            df = pd.DataFrame(history, columns=["Дата", "Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q_total", "Комментарий"])
            for col in ["Q1","Q2","Q3","Q4","Q5","Q6","Q7","Q_total"]:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            st.dataframe(df, width='stretch')
            st.caption(f"Всего записей: {len(df)}")
            if len(df) > 0:
                st.caption(f"Средний Q_total: {df['Q_total'].mean():.4f}")

            csv_history = df.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="📥 Экспорт истории в CSV",
                data=csv_history,
                file_name=f"history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

            if len(df) > 1 and MATPLOTLIB_AVAILABLE:
                st.subheader("Тренд Q_total")
                df['Дата_парс'] = pd.to_datetime(df['Дата'], errors='coerce')
                df_sorted = df.sort_values('Дата_парс')
                fig, ax = plt.subplots(figsize=(10, 4))
                ax.plot(df_sorted['Дата_парс'], df_sorted['Q_total'], marker='o', linestyle='-', color='b')
                ax.set_ylabel('Q_total')
                ax.set_title('Изменение интегрального показателя во времени')
                ax.grid(True, linestyle='--', alpha=0.6)
                plt.xticks(rotation=45)
                plt.tight_layout()
                st.pyplot(fig)
            elif len(df) <= 1:
                st.info("Недостаточно данных для построения тренда (нужно минимум 2 записи)")
        else:
            st.info("Для выбранного КЦ нет сохранённых оценок.")

# ==================== Вкладка 4: Иерархия состояния КЦ ====================
with tabs[4]:
    st.header("Иерархическая структура состояния КЦ")
    try:
        import plotly.graph_objects as go
    except ImportError:
        st.error("Библиотека plotly не установлена. Установите: pip install plotly")
        st.stop()

    all_data = db.get_all_kc_last_assessment()
    if not all_data:
        st.info("Нет данных о КЦ. Загрузите структуру через CSV.")
    else:
        df = pd.DataFrame(all_data, columns=["kc_id", "КЦ", "ЛПУ", "ДО", "Дата", "Q_total", "Комментарий"])
        df["Q_total"] = pd.to_numeric(df["Q_total"], errors='coerce')

        norm = st.session_state.get("normatives", NORMATIVES)
        def get_status(q):
            if pd.isna(q):
                return "Нет данных"
            elif q >= norm['green_threshold']:
                return "Хорошее"
            elif q >= norm['red_threshold']:
                return "Удовлетворительное"
            else:
                return "Критическое"

        df["Статус"] = df["Q_total"].apply(get_status)

        status_options = ["Хорошее", "Удовлетворительное", "Критическое", "Нет данных"]
        selected_status = st.multiselect(
            "Показать КЦ со статусом:",
            options=status_options,
            default=status_options
        )

        filtered_df = df[df["Статус"].isin(selected_status)].copy()

        if filtered_df.empty:
            st.warning("Нет данных с выбранными статусами.")
        else:
            mode = st.radio(
                "Размер секторов:",
                options=["По количеству КЦ (пропорционально)", "Равномерно на всех уровнях"],
                index=0,
                horizontal=True,
                key="mode_radio"
            )

            do_lpu_count = filtered_df.groupby("ДО")["ЛПУ"].nunique().to_dict()
            lpu_kc_count = filtered_df.groupby(["ДО", "ЛПУ"]).size().to_dict()

            nodes = []
            nodes.append({
                "id": "root",
                "parent": "",
                "label": "Все ДО",
                "level": "Корень",
                "status": None,
                "avg_q": None,
                "date": None,
                "comment": None,
                "do_name": None
            })

            for do_name in filtered_df["ДО"].unique():
                do_data = filtered_df[filtered_df["ДО"] == do_name]
                avg_q = do_data["Q_total"].mean()
                status = get_status(avg_q)
                nodes.append({
                    "id": f"do_{do_name}",
                    "parent": "root",
                    "label": do_name,
                    "level": "ДО",
                    "status": status,
                    "avg_q": avg_q,
                    "date": None,
                    "comment": None,
                    "do_name": do_name
                })

            for (do_name, lpu_name), group in filtered_df.groupby(["ДО", "ЛПУ"]):
                avg_q = group["Q_total"].mean()
                status = get_status(avg_q)
                nodes.append({
                    "id": f"lpu_{do_name}_{lpu_name}",
                    "parent": f"do_{do_name}",
                    "label": lpu_name,
                    "level": "ЛПУ",
                    "status": status,
                    "avg_q": avg_q,
                    "date": None,
                    "comment": None,
                    "do_name": do_name
                })

            for _, row in filtered_df.iterrows():
                kc_id = row["kc_id"]
                nodes.append({
                    "id": f"kc_{kc_id}",
                    "parent": f"lpu_{row['ДО']}_{row['ЛПУ']}",
                    "label": row["КЦ"],
                    "level": "КЦ",
                    "status": row["Статус"],
                    "avg_q": row["Q_total"],
                    "date": row["Дата"],
                    "comment": row["Комментарий"],
                    "do_name": row["ДО"]
                })

            nodes_df = pd.DataFrame(nodes)

            if mode == "По количеству КЦ (пропорционально)":
                nodes_df["kc_count"] = 1
                lpu_kc = filtered_df.groupby(["ДО", "ЛПУ"]).size().reset_index(name="kc_count")
                for _, row in lpu_kc.iterrows():
                    mask = (nodes_df["level"] == "ЛПУ") & (nodes_df["label"] == row["ЛПУ"]) & (nodes_df["do_name"] == row["ДО"])
                    nodes_df.loc[mask, "kc_count"] = row["kc_count"]
                do_kc = filtered_df.groupby("ДО").size().reset_index(name="kc_count")
                for _, row in do_kc.iterrows():
                    mask = (nodes_df["level"] == "ДО") & (nodes_df["label"] == row["ДО"])
                    nodes_df.loc[mask, "kc_count"] = row["kc_count"]
                nodes_df.loc[nodes_df["level"] == "Корень", "kc_count"] = len(filtered_df)
                nodes_df["size"] = nodes_df["kc_count"]
            else:
                do_weight = {f"do_{do}": 1.0 for do in filtered_df["ДО"].unique()}
                lpu_weight = {}
                for do_name, lpu_list in filtered_df.groupby("ДО")["ЛПУ"].unique().items():
                    n_lpu = len(lpu_list)
                    for lpu in lpu_list:
                        lpu_weight[f"lpu_{do_name}_{lpu}"] = 1.0 / n_lpu
                kc_weight = {}
                for (do_name, lpu_name), group in filtered_df.groupby(["ДО", "ЛПУ"]):
                    n_kc = len(group)
                    lpu_id = f"lpu_{do_name}_{lpu_name}"
                    for kc_id in group["kc_id"]:
                        kc_weight[f"kc_{kc_id}"] = lpu_weight[lpu_id] / n_kc
                root_weight = len(filtered_df["ДО"].unique())
                def get_size(row):
                    if row["level"] == "Корень":
                        return root_weight
                    elif row["level"] == "ДО":
                        return do_weight.get(row["id"], 0)
                    elif row["level"] == "ЛПУ":
                        return lpu_weight.get(row["id"], 0)
                    else:
                        return kc_weight.get(row["id"], 0)
                nodes_df["size"] = nodes_df.apply(get_size, axis=1)

            color_map = {
                "Хорошее": "#00cc00",
                "Удовлетворительное": "#ff9900",
                "Критическое": "#ff0000",
                "Нет данных": "#dbdbdb"   
            }

            fig = go.Figure(go.Sunburst(
                ids=nodes_df["id"],
                labels=nodes_df["label"],
                parents=nodes_df["parent"],
                values=nodes_df["size"],
                branchvalues="total",
                maxdepth=2,
                marker=dict(colors=nodes_df["status"].map(color_map)),
                hovertemplate='<b>%{label}</b><br>Уровень: %{customdata[0]}<br>Статус: %{customdata[1]}<br>Ср. Q_total: %{customdata[2]:.3f}<br>',
                customdata=nodes_df[["level", "status", "avg_q", "date", "comment"]].values
            ))
            fig.update_layout(
                title=f"Состояние КЦ по иерархии (режим: {mode})",
                margin=dict(t=50, l=0, r=0, b=0)
            )
            st.plotly_chart(fig, width='stretch')
            st.caption("🔍 *Показаны первые два уровня (Корень и ДО). Кликните на ДО, чтобы увидеть его ЛПУ. Кликните на ЛПУ — чтобы раскрыть список КЦ. Используйте кнопку 'Home' на панели инструментов графика, чтобы вернуться к корню.*")

            st.subheader("Детализация по отфильтрованным КЦ")
            display_cols = ["ДО", "ЛПУ", "КЦ", "Дата", "Q_total", "Статус", "Комментарий"]
            st.dataframe(filtered_df[display_cols], width='stretch', height=400)

            csv_all = filtered_df[display_cols].to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="📥 Экспорт отфильтрованных данных в CSV",
                data=csv_all,
                file_name=f"kc_status_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

# ==================== Вкладка 5: Настройки ====================
with tabs[5]:
    st.header("Настройка нормативов и весов")
    st.warning("Изменения применяются сразу и действуют до перезапуска приложения. Для сброса к исходным значениям нажмите кнопку «Сброс».")

    if "normatives" not in st.session_state:
        st.session_state.normatives = NORMATIVES.copy()

    norm = st.session_state.normatives

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Пороговые значения")
        norm['green_threshold'] = st.number_input(
            "Зелёный порог (green_threshold)",
            min_value=0.0, max_value=1.0, value=norm['green_threshold'], step=0.05,
            help="Если Q_total >= этого значения – состояние 'Хорошее'"
        )
        norm['red_threshold'] = st.number_input(
            "Красный порог (red_threshold)",
            min_value=0.0, max_value=1.0, value=norm['red_threshold'], step=0.05,
            help="Если Q_total < этого значения – состояние 'Критическое'"
        )
        st.divider()
        st.subheader("Допустимые значения")
        norm['N_dop'] = st.number_input(
            "Допустимое число отклонений (N_dop)",
            min_value=1, value=norm['N_dop'], step=1,
            help="Для расчёта Q1"
        )
        norm['P_dop'] = st.number_input(
            "Допустимая доля аномалий (P_dop)",
            min_value=0.0, max_value=1.0, value=norm['P_dop'], step=0.001, format="%.3f",
            help="Для расчёта Q3"
        )
        norm['E_dop'] = st.number_input(
            "Допустимая доля ошибок (E_dop)",
            min_value=0.0, max_value=1.0, value=norm['E_dop'], step=0.0001, format="%.4f",
            help="Для расчёта Q4"
        )

    with col_right:
        st.subheader("Веса показателей (сумма должна быть 1)")
        w1 = st.number_input("Вес Q1", min_value=0.0, max_value=1.0, value=norm['weight_Q1'], step=0.01)
        w2 = st.number_input("Вес Q2", min_value=0.0, max_value=1.0, value=norm['weight_Q2'], step=0.01)
        w3 = st.number_input("Вес Q3", min_value=0.0, max_value=1.0, value=norm['weight_Q3'], step=0.01)
        w4 = st.number_input("Вес Q4", min_value=0.0, max_value=1.0, value=norm['weight_Q4'], step=0.01)
        w5 = st.number_input("Вес Q5", min_value=0.0, max_value=1.0, value=norm['weight_Q5'], step=0.01)
        w6 = st.number_input("Вес Q6", min_value=0.0, max_value=1.0, value=norm['weight_Q6'], step=0.01)
        w7 = st.number_input("Вес Q7", min_value=0.0, max_value=1.0, value=norm['weight_Q7'], step=0.01)

        total_weight = w1 + w2 + w3 + w4 + w5 + w6 + w7
        if abs(total_weight - 1.0) > 0.0001:
            st.warning(f"Сумма весов = {total_weight:.3f}, рекомендуется 1.0")

        norm['weight_Q1'] = w1
        norm['weight_Q2'] = w2
        norm['weight_Q3'] = w3
        norm['weight_Q4'] = w4
        norm['weight_Q5'] = w5
        norm['weight_Q6'] = w6
        norm['weight_Q7'] = w7

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("💾 Сохранить настройки в сессии"):
            st.success("Настройки сохранены (действуют до перезапуска)")
    with col_btn2:
        if st.button("↩️ Сброс к заводским"):
            del st.session_state.normatives
            st.rerun()
            
            
    st.divider()
    st.subheader("Загрузка структуры показателей из Excel")
    if st.button("📂 Загрузить файл форма.xlsx и заполнить показатели"):
        uploaded_form = st.file_uploader("Выберите файл Excel", type=["xlsx"], key="form_uploader")
        if uploaded_form:
            try:
                indicators = db.parse_excel_indicators(uploaded_form.getvalue())
                # Удалим старые показатели (чтобы не дублировать)
                conn = sqlite3.connect(constants.DB_NAME)
                cur = conn.cursor()
                cur.execute("DELETE FROM indicators")
                conn.commit()
                conn.close()
                # Добавляем новые
                for ind in indicators:
                    db.add_indicator(
                        parent_id=None,
                        code=ind['code'],
                        name=ind['name'],
                        level=ind['level'],
                        unit=ind['unit'],
                        sort_order=None,
                        direction=ind.get('direction')
                    )
                st.success(f"Загружено {len(indicators)} показателей.")
                st.rerun()
            except Exception as e:
                st.error(f"Ошибка: {e}")

# ==================== Вкладка 6: Ручной ввод данных автоматизации ====================
with tabs[6]:
    st.header("Ручной ввод данных по системам автоматизации")
    st.caption("Заполните данные для каждого ДО по структуре из Excel. Данные сохраняются в базу.")

    # Направление (выше ДО)
    direction = st.selectbox("Направление", options=constants.DIRECTIONS, key="auto_direction")

    # ДО
    transgas_names = list(st.session_state.transgas_dict.keys())
    selected_transgas = st.selectbox("ДО (Трансгаз)", options=transgas_names, key="auto_transgas")
    if selected_transgas:
        transgas_id = st.session_state.transgas_dict[selected_transgas]
    else:
        transgas_id = None

    if transgas_id is not None:
        # Выбор типа системы
        system_types = list(constants.AUTOMATION_TREE.keys())
        system_type = st.selectbox("Тип системы автоматизации", options=system_types, key="auto_system_type")

        if system_type:
            tree = constants.AUTOMATION_TREE[system_type]
            children = tree.get("children", [])

            # Выбор level1
            if len(children) == 1:
                level1 = children[0]
                st.info(f"Подтип: {level1}")
            else:
                level1 = st.selectbox("Выберите подтип", options=children, key="auto_level1")

            leaf_attr = tree["leaf_attributes"].get(level1)
            if leaf_attr:
                level2_options = leaf_attr.get("level2_options", [])
                if len(level2_options) == 0 or (len(level2_options) == 1 and level2_options[0] == ""):
                    level2 = ""
                else:
                    level2 = st.selectbox("Выберите категорию", options=level2_options, key="auto_level2")

                level3_map = leaf_attr["level3_map"]
                if level2 in level3_map:
                    level3_list = level3_map[level2]
                else:
                    level3_list = level3_map.get("", [])

                
                year = st.number_input("Год данных", min_value=2000, max_value=2100, step=1, key="auto_year", value=datetime.now().year)
                st.subheader("Ввод числовых значений")
                values = {}
                comment = st.text_input("Комментарий (общий для всех записей)", key="auto_comment")

                for attr in level3_list:
                    values[attr] = st.number_input(f"{attr}", min_value=0.0, step=0.1, format="%.2f", key=f"val_{attr}")

                if st.button("Сохранить данные", key="auto_save"):
                    for attr, val in values.items():
                        if val != 0.0 or st.checkbox(f"Сохранить нулевое значение для {attr}?", key=f"zero_{attr}"):
                            # Используем upsert вместо save
                            db.upsert_automation_data(
                                transgas_id, None, direction, system_type,
                                level1, level2, attr, val, comment, year=year
                            )
                    st.success("Данные сохранены!")
                    st.rerun()
            else:
                st.error("Не удалось найти структуру атрибутов для выбранного подтипа.")

    # Просмотр сохранённых данных с возможностью редактирования/удаления
    st.divider()
    st.subheader("Просмотр и редактирование данных")
    if transgas_id is not None:
        data_rows = db.get_automation_data(transgas_id, lpu_id=None)
        if data_rows:
            df_auto = pd.DataFrame(data_rows, columns=["id","transgas_id","lpu_id","direction","system_type","level1","level2","level3","value","comment","year"])
            df_auto["ДО"] = df_auto["transgas_id"].map(st.session_state.transgas_dict_rev)
            df_auto = df_auto.drop(columns=["transgas_id","lpu_id"])
            cols = ["id","ДО","direction","system_type","level1","level2","level3","value","comment","year"]
            df_auto = df_auto[cols]
            st.dataframe(df_auto, use_container_width=True)

            # Редактирование/удаление каждой записи
            for _, row in df_auto.iterrows():
                with st.expander(f"Запись {row['id']}: {row['ДО']} / {row['system_type']} - {row['level3']} = {row['value']}"):
                    new_value = st.number_input("Значение", value=row['value'], step=0.1, key=f"edit_val_{row['id']}")
                    new_comment = st.text_input("Комментарий", value=row['comment'] or "", key=f"edit_com_{row['id']}")
                    col_edit, col_del = st.columns(2)
                    with col_edit:
                        if st.button("Сохранить изменения", key=f"save_{row['id']}"):
                            db.update_automation_data(
                                row['id'], transgas_id, None, row['direction'],
                                row['system_type'], row['level1'], row['level2'],
                                row['level3'], new_value, new_comment
                            )
                            st.success("Обновлено")
                            st.rerun()
                    with col_del:
                        if st.button("Удалить", key=f"del_{row['id']}"):
                            db.delete_automation_data(row['id'])
                            st.success("Удалено")
                            st.rerun()
        else:
            st.info("Нет сохранённых данных для выбранного ДО.")
    else:
        st.info("Выберите ДО для просмотра данных.")

# ==================== Вкладка 7: Иерархия автоматизации (с фильтрами) ====================
with tabs[7]:
    st.header("Иерархическая структура систем автоматизации")
    
    try:
        import plotly.graph_objects as go
    except ImportError:
        st.error("Библиотека plotly не установлена. Установите: pip install plotly")
        st.stop()

    all_auto = db.get_automation_data()
    if not all_auto:
        st.info("Нет данных автоматизации. Заполните их на вкладке 'Данные автоматизации'.")
    else:
        df = pd.DataFrame(all_auto, columns=["id","transgas_id","lpu_id","direction","system_type","level1","level2","level3","value","comment","year"])
        df["year"] = pd.to_numeric(df["year"], errors='coerce').fillna(0).astype(int)
        # Фильтруем только без ЛПУ
        df = df[df["lpu_id"].isna()]
        
        if df.empty:
            st.info("Нет данных без привязки к ЛПУ. Вводите данные на вкладке 'Данные автоматизации', выбирая только ДО.")
        else:
            # Фильтры
            st.sidebar.markdown("---")
            st.sidebar.subheader("Фильтры для иерархии")
            years = sorted(df["year"].unique())
            if not years:
                st.error("Нет данных с годом.")
                st.stop()
            default_year = max(years)
            selected_year = st.sidebar.selectbox("Год", years, index=years.index(default_year), key="year_hierarchy")
            directions = ["Все"] + sorted(df["direction"].unique().tolist())
            selected_dir = st.sidebar.selectbox("Направление", directions, key="dir_hierarchy")
            
            # Применяем фильтры
            filtered = df[df["year"] == selected_year].copy()
            if selected_dir != "Все":
                filtered = filtered[filtered["direction"] == selected_dir]
            
            if filtered.empty:
                st.warning(f"Нет данных за {selected_year} год и выбранное направление.")
                st.stop()
            
            # Группируем
            grouped = filtered.groupby(["direction","transgas_id","system_type","level1","level2","level3"], as_index=False)["value"].sum()
            grouped["ДО"] = grouped["transgas_id"].map(st.session_state.transgas_dict_rev)
            
            # Режим размера
            mode = st.radio(
                "Размер секторов:",
                ["По сумме значений", "Равномерно (количество атрибутов)"],
                index=0,
                horizontal=True,
                key="mode_auto"
            )
            depth = st.slider(
                "Глубина отображения (уровней от корня)",
                min_value=1, max_value=6, value=3, step=1,
                help="1 – только корень; 2 – корень+направления; 3 – корень+направления+ДО; 4 – +системы; 5 – +level1; 6 – все уровни."
            )
            
            # Построение sunburst
            nodes = []
            root_id = "root"
            nodes.append({"id": root_id, "parent": "", "label": "Все объекты", "level": "root", "value": 0})
            
            for _, row in grouped.iterrows():
                direction = row["direction"]
                do_id_val = row["transgas_id"]
                stype = row["system_type"]
                l1_raw = row["level1"]
                l2_raw = row["level2"]
                l3 = row["level3"]
                val = row["value"]
                
                leaf_val = 1 if mode == "Равномерно (количество атрибутов)" else val
                
                # Направление
                dir_id = f"dir_{direction}"
                if dir_id not in [n["id"] for n in nodes]:
                    nodes.append({"id": dir_id, "parent": root_id, "label": direction, "level": "direction", "value": 0})
                
                # ДО
                do_id = f"do_{do_id_val}"
                if do_id not in [n["id"] for n in nodes]:
                    do_label = st.session_state.transgas_dict_rev.get(do_id_val, str(do_id_val))
                    nodes.append({"id": do_id, "parent": dir_id, "label": do_label, "level": "do", "value": 0})
                
                # Тип системы
                stype_id = f"st_{do_id_val}_{stype}"
                if stype_id not in [n["id"] for n in nodes]:
                    nodes.append({"id": stype_id, "parent": do_id, "label": stype, "level": "system_type", "value": 0})
                
                # Уровень 1 – если не пустой и не совпадает с system_type
                if l1_raw and l1_raw != "" and l1_raw != stype:
                    l1 = l1_raw
                    l1_id = f"l1_{do_id_val}_{stype}_{l1}"
                    if l1_id not in [n["id"] for n in nodes]:
                        nodes.append({"id": l1_id, "parent": stype_id, "label": l1, "level": "level1", "value": 0})
                    current_parent = l1_id
                else:
                    current_parent = stype_id
                
                # Уровень 2
                if l2_raw and l2_raw != "":
                    l2 = l2_raw
                    l2_id = f"l2_{do_id_val}_{stype}_{l1_raw}_{l2}"
                    if l2_id not in [n["id"] for n in nodes]:
                        nodes.append({"id": l2_id, "parent": current_parent, "label": l2, "level": "level2", "value": 0})
                    current_parent = l2_id
                
                # Лист
                l3_id = f"l3_{do_id_val}_{stype}_{l1_raw}_{l2_raw}_{l3}"
                nodes.append({"id": l3_id, "parent": current_parent, "label": l3, "level": "level3", "value": leaf_val})
            
            # Пересчёт значений родителей
            node_dict = {node["id"]: node for node in nodes}
            for node in nodes:
                if node["level"] != "level3":
                    node["value"] = 0
            for node in nodes:
                if node["level"] == "level3":
                    parent_id = node["parent"]
                    while parent_id and parent_id in node_dict:
                        node_dict[parent_id]["value"] += node["value"]
                        parent_id = node_dict[parent_id]["parent"]
            
            nodes_df = pd.DataFrame(nodes)
            color_map = {
                "root": "#2c3e50",
                "direction": "#3498db",
                "do": "#2980b9",
                "system_type": "#16a085",
                "level1": "#27ae60",
                "level2": "#f1c40f",
                "level3": "#e67e22"
            }
            colors = nodes_df["level"].map(color_map)
            
            fig = go.Figure(go.Sunburst(
                ids=nodes_df["id"],
                labels=nodes_df["label"],
                parents=nodes_df["parent"],
                values=nodes_df["value"],
                branchvalues="total",
                maxdepth=depth,
                marker=dict(colors=colors),
                hovertemplate='<b>%{label}</b><br>Уровень: %{customdata}<br>Значение: %{value}<extra></extra>',
                customdata=nodes_df["level"]
            ))
            fig.update_layout(
                title=f"Иерархия систем автоматизации ({selected_year} год, направление: {selected_dir if selected_dir != 'Все' else 'все'})",
                margin=dict(t=50, l=0, r=0, b=0)
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption("🔍 *Кликните на сектор, чтобы углубиться. Кнопка 'Home' возвращает к корню.*")
            
            st.subheader("Детализация данных")
            st.dataframe(grouped[["direction","ДО","system_type","level1","level2","level3","value"]], use_container_width=True)
                
# ==================== Вкладка 8: Расширенная аналитика автоматизации ====================
with tabs[8]:
    st.header("Расширенная аналитика систем автоматизации")
    st.caption("Проценты автоматизации, возрастная структура, сводки по направлениям и ДО.")

    all_auto = db.get_automation_data()
    if not all_auto:
        st.info("Нет данных автоматизации. Заполните их на вкладке 'Данные автоматизации'.")
        st.stop()

    df = pd.DataFrame(all_auto, columns=["id","transgas_id","lpu_id","direction","system_type","level1","level2","level3","value","comment","year"])
    df["year"] = pd.to_numeric(df["year"], errors='coerce').fillna(0).astype(int)

    # Фильтры
    st.sidebar.markdown("---")
    st.sidebar.subheader("Фильтры аналитики")
    years = sorted(df["year"].unique())
    if not years:
        st.error("Нет данных с указанным годом.")
        st.stop()
    default_year = max(years)
    selected_year = st.sidebar.selectbox("Год", years, index=years.index(default_year), key="year_analytics")
    directions = ["Все"] + sorted(df["direction"].unique().tolist())
    selected_dir = st.sidebar.selectbox("Направление", directions, key="dir_analytics")
    do_names = ["Все"] + sorted(df["transgas_id"].unique().tolist())
    transgas_dict_rev = {tg_id: name for name, tg_id in st.session_state.transgas_dict.items()}
    selected_do = st.sidebar.selectbox("ДО", do_names, format_func=lambda x: transgas_dict_rev.get(x, "Все") if x != "Все" else "Все", key="do_analytics")
    system_types = sorted(df["system_type"].unique().tolist())
    selected_systems = st.sidebar.multiselect("Типы систем", system_types, default=system_types, key="systems_analytics")

    # Применяем фильтры
    filtered = df[df["year"] == selected_year].copy()
    if selected_dir != "Все":
        filtered = filtered[filtered["direction"] == selected_dir]
    if selected_do != "Все":
        filtered = filtered[filtered["transgas_id"] == selected_do]
    if selected_systems:
        filtered = filtered[filtered["system_type"].isin(selected_systems)]

    if filtered.empty:
        st.warning(f"Нет данных за {selected_year} год с выбранными фильтрами.")
        st.stop()

    st.subheader(f"Общие показатели за {selected_year} год")

    # 1. Газопроводы и отводы (СЛТМ) с разбивкой по направлениям
    gas_pipes = filtered[filtered["system_type"] == "СЛТМ"]
    if not gas_pipes.empty:
        st.subheader("Газопроводы и отводы")
        # Группируем по направлению
        gas_by_dir = gas_pipes.groupby(["direction", "level2"])["value"].sum().reset_index()
        directions_gas = gas_by_dir["direction"].unique()
        tm_values = []
        non_tm_values = []
        for d in directions_gas:
            tm = gas_by_dir[(gas_by_dir["direction"] == d) & (gas_by_dir["level2"] == "телемеханизированно, км")]["value"].sum()
            non_tm = gas_by_dir[(gas_by_dir["direction"] == d) & (gas_by_dir["level2"] == "не тм")]["value"].sum()
            tm_values.append(tm)
            non_tm_values.append(non_tm)
        
        # Столбчатая диаграмма
        fig_gas = go.Figure(data=[
            go.Bar(name="Телемеханизировано", x=directions_gas, y=tm_values),
            go.Bar(name="Не телемеханизировано", x=directions_gas, y=non_tm_values)
        ])
        fig_gas.update_layout(barmode="stack", title="Длина газопроводов по направлениям")
        st.plotly_chart(fig_gas, use_container_width=True)

        # Таблица процентов
        gas_stats = []
        for d, tm, nt in zip(directions_gas, tm_values, non_tm_values):
            total = tm + nt
            pct = (tm / total * 100) if total > 0 else 0
            gas_stats.append({"Направление": d, "Всего (км)": total, "Телемех (км)": tm, "% автоматизации": f"{pct:.1f}%"})
        st.dataframe(pd.DataFrame(gas_stats), use_container_width=True)

        # Круговая диаграмма для общего итога по всем направлениям
        total_all = sum(tm_values) + sum(non_tm_values)
        if total_all > 0:
            fig_pie_gas = go.Figure(data=[go.Pie(labels=["Телемех", "Не телемех"], values=[sum(tm_values), sum(non_tm_values)], hole=0.3)])
            fig_pie_gas.update_layout(title="Общая автоматизация газопроводов (все направления)")
            st.plotly_chart(fig_pie_gas, use_container_width=True)

    # 2. Возрастная структура по типам систем с круговыми диаграммами
    st.subheader("Возрастная структура")
    age_categories = {
        "АСУ ТП старше 15 лет": "устаревшие",
        "АСУ ТП не старше 15 лет": "современные",
        "не микропроцессорные": "немодернизированные",
        "САУ ГПА старше 15 лет": "устаревшие",
        "САУ ГПА не старше 15 лет": "современные",
        "САУ ГРС старше 15 лет": "устаревшие",
        "САУ ГРС не старше 15 лет": "современные",
        "нет САУ": "немодернизированные",
        "САУ ГИС старше 15 лет": "устаревшие",
        "САУ ГИС не старше 15 лет": "современные",
        "САУ УРГ старше 15 лет": "устаревшие",
        "САУ УРГ не старше 15 лет": "современные",
        "АСУ Э старше 15 лет": "устаревшие",
        "АСУ Э не старше 15 лет": "современные",
        "АСУ ТП ЭСН старше 15 лет": "устаревшие",
        "АСУ ТП ЭСН не старше 15 лет": "современные",
        "АСПС, КЗиПТ старше 15 лет": "устаревшие",
        "АСПС, КЗиПТ не старше 15 лет": "современные",
        "Не микропроцессорные": "немодернизированные",
        "СПАиКЗ старше 15 лет": "устаревшие",
        "СПАиКЗ не старше 15 лет": "современные",
    }
    filtered["category"] = filtered["level3"].map(age_categories).fillna("другое")

    # Для каждой системы: столбчатая диаграмма по направлениям и круговые диаграммы по направлениям
    for sys in filtered["system_type"].unique():
        sys_data = filtered[filtered["system_type"] == sys]
        if sys_data.empty:
            continue
        # Группируем по направлению и категории
        age_by_dir = sys_data.groupby(["direction", "category"])["value"].sum().reset_index()
        if age_by_dir.empty:
            continue
        st.write(f"### {sys}")
        col1, col2 = st.columns(2)
        with col1:
            # Столбчатая группированная по направлениям
            pivot = age_by_dir.pivot(index="direction", columns="category", values="value").fillna(0)
            fig_bar = go.Figure()
            for cat in ["современные", "устаревшие", "немодернизированные", "другое"]:
                if cat in pivot.columns:
                    fig_bar.add_trace(go.Bar(name=cat, x=pivot.index, y=pivot[cat]))
            fig_bar.update_layout(barmode="group", title=f"{sys} – по направлениям")
            st.plotly_chart(fig_bar, use_container_width=True)
        with col2:
            # Для каждого направления – круговая диаграмма
            dirs = age_by_dir["direction"].unique()
            selected_dir_pie = st.selectbox(f"Направление для круговой диаграммы ({sys})", dirs, key=f"pie_dir_{sys}")
            pie_data = age_by_dir[age_by_dir["direction"] == selected_dir_pie]
            if not pie_data.empty:
                fig_pie = go.Figure(data=[go.Pie(labels=pie_data["category"], values=pie_data["value"], hole=0.3)])
                fig_pie.update_layout(title=f"{sys} – {selected_dir_pie}")
                st.plotly_chart(fig_pie, use_container_width=True)

        # Дополнительно: процент современных по направлениям (таблица)
        total_per_dir = age_by_dir.groupby("direction")["value"].sum().reset_index()
        modern_per_dir = age_by_dir[age_by_dir["category"] == "современные"].groupby("direction")["value"].sum().reset_index()
        modern_pct = modern_per_dir.merge(total_per_dir, on="direction", suffixes=("_mod", "_tot"))
        modern_pct["% современных"] = (modern_pct["value_mod"] / modern_pct["value_tot"] * 100).fillna(0)
        st.dataframe(modern_pct[["direction", "% современных"]].rename(columns={"direction": "Направление"}), use_container_width=True)

    # 3. Сводка по ДО (таблица)
    st.subheader("Сводка по ДО")
    do_summary = filtered.groupby(["transgas_id", "system_type"])["value"].sum().reset_index()
    do_summary["ДО"] = do_summary["transgas_id"].map(transgas_dict_rev)
    st.dataframe(do_summary[["ДО", "system_type", "value"]].sort_values(["ДО", "system_type"]), use_container_width=True)

    # 4. Столбчатые и круговые диаграммы по ДО для выбранной системы
    st.subheader("Детализация по ДО (выберите систему)")
    selected_sys_detail = st.selectbox("Тип системы", options=["Все"] + system_types)
    if selected_sys_detail != "Все":
        sys_detail = filtered[filtered["system_type"] == selected_sys_detail]
        if not sys_detail.empty:
            if selected_sys_detail == "СЛТМ":
                # Газопроводы: разбивка на телемех/не телемех
                do_gas = sys_detail.groupby(["transgas_id", "level2"])["value"].sum().reset_index()
                do_gas["ДО"] = do_gas["transgas_id"].map(transgas_dict_rev)
                pivot_do = do_gas.pivot(index="ДО", columns="level2", values="value").fillna(0)
                pivot_do = pivot_do.rename(columns={"телемеханизированно, км": "Телемех", "не тм": "Не телемех"})
                fig_do = go.Figure(data=[
                    go.Bar(name="Телемех", x=pivot_do.index, y=pivot_do["Телемех"]),
                    go.Bar(name="Не телемех", x=pivot_do.index, y=pivot_do["Не телемех"])
                ])
                fig_do.update_layout(barmode="stack", title=f"{selected_sys_detail} – длина по ДО")
                st.plotly_chart(fig_do, use_container_width=True)

                # Круговая диаграмма по каждому ДО (выбор)
                do_list = pivot_do.index.tolist()
                selected_do_pie = st.selectbox("Выберите ДО для круговой диаграммы", do_list)
                if selected_do_pie:
                    tm_val = pivot_do.loc[selected_do_pie, "Телемех"]
                    nt_val = pivot_do.loc[selected_do_pie, "Не телемех"]
                    fig_pie_do = go.Figure(data=[go.Pie(labels=["Телемех", "Не телемех"], values=[tm_val, nt_val], hole=0.3)])
                    fig_pie_do.update_layout(title=f"{selected_sys_detail} – {selected_do_pie}")
                    st.plotly_chart(fig_pie_do, use_container_width=True)

            else:
                # Остальные системы: разбивка по возрасту
                sys_detail["category"] = sys_detail["level3"].map(age_categories).fillna("другое")
                do_age = sys_detail.groupby(["transgas_id", "category"])["value"].sum().reset_index()
                do_age["ДО"] = do_age["transgas_id"].map(transgas_dict_rev)
                pivot_do = do_age.pivot(index="ДО", columns="category", values="value").fillna(0)
                cols_order = ["современные", "устаревшие", "немодернизированные", "другое"]
                pivot_do = pivot_do[[c for c in cols_order if c in pivot_do.columns]]
                fig_do = go.Figure()
                for col in pivot_do.columns:
                    fig_do.add_trace(go.Bar(name=col, x=pivot_do.index, y=pivot_do[col]))
                fig_do.update_layout(barmode="group", title=f"{selected_sys_detail} – распределение по ДО")
                st.plotly_chart(fig_do, use_container_width=True)

                # Круговая диаграмма по каждому ДО
                do_list = pivot_do.index.tolist()
                selected_do_pie = st.selectbox("Выберите ДО для круговой диаграммы", do_list)
                if selected_do_pie:
                    values = pivot_do.loc[selected_do_pie].values
                    labels = pivot_do.columns
                    fig_pie_do = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.3)])
                    fig_pie_do.update_layout(title=f"{selected_sys_detail} – {selected_do_pie}")
                    st.plotly_chart(fig_pie_do, use_container_width=True)
        else:
            st.info("Нет данных для выбранной системы.")

    # 5. Детальные данные
    with st.expander("Детальные данные"):
        st.dataframe(filtered, use_container_width=True)

# Вкладка 9: Форма отчёта (улучшенная, без подвисаний)
with tabs[9]:
    st.header("Форма отчёта по автоматизации и телемеханизации")
    st.caption("Редактируйте таблицу и нажмите Сохранить. Изменения применяются только после сохранения.")

    # Выбор ДО
    transgas_names = list(st.session_state.transgas_dict.keys())
    selected_transgas = st.selectbox("ДО", options=transgas_names, key="form_transgas_new")
    if not selected_transgas:
        st.warning("Выберите ДО")
        st.stop()
    transgas_id = st.session_state.transgas_dict[selected_transgas]

    # Выбор года (числовой ввод)
    available_years = db.get_available_years(transgas_id)
    default_year = datetime.now().year
    if available_years:
        st.caption(f"Уже есть данные за годы: {', '.join(map(str, available_years))}")
    year = st.number_input("Год", min_value=2000, max_value=2100, value=default_year, step=1, key="form_year_input")

    # Получаем все показатели
    indicators = db.get_indicators()
    if not indicators:
        st.info("Сначала загрузите структуру показателей (выполните инициализацию).")
        st.stop()

    # Получаем существующие данные
    existing_rows = db.get_form_data(transgas_id, year)
    # existing_rows: list of (indicator_id, name, unit, value, comment)
    existing_dict = {row[0]: (row[3], row[4]) for row in existing_rows}  # id -> (value, comment)

    # Создаём DataFrame для редактирования
    edit_df = pd.DataFrame(indicators)
    edit_df = edit_df[['id', 'name', 'unit', 'level']]
    edit_df['value'] = 0.000
    edit_df['comment'] = ''
    for ind_id, (val, comm) in existing_dict.items():
        edit_df.loc[edit_df['id'] == ind_id, 'value'] = val
        edit_df.loc[edit_df['id'] == ind_id, 'comment'] = comm
    # После создания edit_df, до st.data_editor

    # Добавляем колонку статуса
    edit_df['статус'] = edit_df.apply(
        lambda row: '✅' if (row['value'] != 0.0 or (row['comment'] and row['comment'].strip())) else '',
        axis=1
    )

    edited = st.data_editor(
        edit_df,
        column_config={
            "name": "Показатель",
            "unit": "Ед. изм.",
            "level_display": "Уровень",
            "value": st.column_config.NumberColumn("Значение", step=0.1, format="%.3f"),
            "comment": st.column_config.TextColumn("Комментарий"),
            "статус": st.column_config.TextColumn("Статус", width="small")
        },
        column_order=["name", "unit", "level_display", "value", "comment", "статус"],
        hide_index=True,
        use_container_width=True,
        height=800
    )

    if st.button("💾 Сохранить все изменения"):
        # Удаляем старые данные для этого ДО/года
        db.delete_form_data(transgas_id, year)
        # Сохраняем новые
        for _, row in edited.iterrows():
            if row['value'] != 0.0 or row['comment']:
                db.upsert_form_data(transgas_id, year, row['id'], row['value'], row['comment'])
        st.success(f"Данные для {selected_transgas} за {year} год сохранены.")
        st.rerun()


# Вкладка 10: Расширенная аналитика (универсальная логика)
with tabs[10]:
    st.header("Аналитика автоматизации и современности")
    st.caption("Круговые диаграммы — общая картина по всем ДО; столбчатые — детализация по ДО")
    
    try:
        import plotly.express as px
        import plotly.graph_objects as go
    except ImportError:
        st.error("Установите plotly: pip install plotly")
        st.stop()
    
    # Получение данных из БД
    conn = sqlite3.connect(constants.DB_NAME)
    cur = conn.cursor()
    
    # Все доступные годы
    cur.execute("SELECT DISTINCT year FROM form_data ORDER BY year DESC")
    years = [row[0] for row in cur.fetchall()]
    if not years:
        st.info("Нет данных. Заполните форму.")
        conn.close()
        st.stop()
    
    selected_year = st.selectbox("Год", options=years, index=0, key="analytics_year_main")
    
    # Загружаем все данные за выбранный год
    cur.execute('''
        SELECT fd.transgas_id, i.code, i.name, i.unit, fd.value
        FROM form_data fd
        JOIN indicators i ON fd.indicator_id = i.id
        WHERE fd.year = ?
    ''', (selected_year,))
    rows = cur.fetchall()
    conn.close()
    
    df = pd.DataFrame(rows, columns=["transgas_id","code","name","unit","value"])
    if df.empty:
        st.warning("Нет данных за выбранный год.")
        st.stop()
    
    df["ДО"] = df["transgas_id"].map(st.session_state.transgas_dict_rev)
    
    # Дедупликация
    dup_check = df.groupby(["ДО", "code"]).size().reset_index(name="count")
    if (dup_check["count"] > 1).any():
        st.warning("⚠️ Обнаружены дубликаты данных для некоторых ДО и показателей. Значения усреднены (взято первое).")
        df = df.groupby(["ДО", "code"], as_index=False).agg({"value": "first", "name": "first", "unit": "first", "transgas_id": "first"})
    
    # Выбор режима отображения
    view_mode = st.radio("Режим отображения", ["Общая круговая диаграмма", "По ДО (столбчатая)"], horizontal=True)
    
    # ------------------------------------------------------------------
    # 1. ГПА
    # ------------------------------------------------------------------
    st.subheader("1. Газоперекачивающие агрегаты (ГПА)")
    
    total_gpa = df[df["code"] == "GPA_TOTAL"][["ДО","value"]].rename(columns={"value":"Всего"})
    with_sau = df[df["code"] == "GPA_WITH_SAU"][["ДО","value"]].rename(columns={"value":"Оснащены САУ"})
    oper = df[df["code"] == "SAU_GPA_OPER"][["ДО","value"]].rename(columns={"value":"САУ в эксплуатации"})
    recon = df[df["code"] == "SAU_GPA_RECON"][["ДО","value"]].rename(columns={"value":"САУ требуют реконструкции"})
    
    gpa_data = total_gpa.merge(with_sau, on="ДО", how="outer") \
                        .merge(oper, on="ДО", how="outer") \
                        .merge(recon, on="ДО", how="outer") \
                        .fillna(0)
    
    if not gpa_data.empty and (gpa_data["Всего"] > 0).any():
        # Если есть оба кода (опера и рекон), то современные = опера - рекон (но не больше оснащённых)
        if "САУ в эксплуатации" in gpa_data.columns and "САУ требуют реконструкции" in gpa_data.columns:
            gpa_data["Современные_raw"] = gpa_data["САУ в эксплуатации"] - gpa_data["САУ требуют реконструкции"]
            gpa_data["Современные"] = gpa_data["Современные_raw"].clip(lower=0)
            gpa_data["Требуют реконструкции"] = gpa_data["САУ требуют реконструкции"].clip(lower=0)
            # Если оснащены меньше, чем современные+рекон, подрезаем
            gpa_data["Оснащены САУ"] = gpa_data[["Оснащены САУ", "САУ в эксплуатации"]].max(axis=1)  # берём большее из двух
        else:
            # Если нет кода реконструкции, современные = опера (или 0)
            gpa_data["Современные"] = gpa_data["САУ в эксплуатации"]
            gpa_data["Требуют реконструкции"] = gpa_data["Оснащены САУ"] - gpa_data["Современные"]
        
        # Коррекция: оснащены не могут быть больше всего
        gpa_data["Оснащены САУ"] = gpa_data["Оснащены САУ"].clip(upper=gpa_data["Всего"])
        gpa_data["Современные"] = gpa_data["Современные"].clip(upper=gpa_data["Оснащены САУ"])
        gpa_data["Требуют реконструкции"] = (gpa_data["Оснащены САУ"] - gpa_data["Современные"]).clip(lower=0)
        gpa_data["Не оснащены"] = (gpa_data["Всего"] - gpa_data["Оснащены САУ"]).clip(lower=0)
        
        if view_mode == "Общая круговая диаграмма":
            total_all = gpa_data["Всего"].sum()
            modern_all = gpa_data["Современные"].sum()
            recon_all = gpa_data["Требуют реконструкции"].sum()
            no_sau_all = gpa_data["Не оснащены"].sum()
            labels, values = [], []
            if modern_all > 0:
                labels.append("Современные (не требуют реконструкции)"); values.append(modern_all)
            if recon_all > 0:
                labels.append("Оснащены, требуют реконструкции"); values.append(recon_all)
            if no_sau_all > 0:
                labels.append("Не оснащены"); values.append(no_sau_all)
            if labels:
                fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.3)])
                fig.update_layout(title=f"Состояние ГПА в {selected_year} году (все ДО)")
                st.plotly_chart(fig, use_container_width=True)
        else:
            fig = go.Figure()
            if (gpa_data["Современные"] > 0).any():
                fig.add_trace(go.Bar(name="Современные", x=gpa_data["ДО"], y=gpa_data["Современные"], marker_color="green"))
            if (gpa_data["Требуют реконструкции"] > 0).any():
                fig.add_trace(go.Bar(name="Оснащены, требуют реконструкции", x=gpa_data["ДО"], y=gpa_data["Требуют реконструкции"], marker_color="orange"))
            if (gpa_data["Не оснащены"] > 0).any():
                fig.add_trace(go.Bar(name="Не оснащены", x=gpa_data["ДО"], y=gpa_data["Не оснащены"], marker_color="red"))
            fig.update_layout(barmode="stack", title=f"Состояние ГПА по ДО ({selected_year})", yaxis_title="Количество ГПА")
            st.plotly_chart(fig, use_container_width=True)
        st.dataframe(gpa_data, use_container_width=True)
    else:
        st.info("Нет данных по ГПА (нужны коды GPA_TOTAL, GPA_WITH_SAU, SAU_GPA_OPER, SAU_GPA_RECON).")
    
    # ------------------------------------------------------------------
    # 2. КЦ (компрессорные цеха)
    # ------------------------------------------------------------------
    st.subheader("2. Компрессорные цеха (КЦ)")
    
    total_kc = df[df["code"] == "KC_TOTAL"][["ДО","value"]].rename(columns={"value":"Всего"})
    with_sa = df[df["code"] == "KC_WITH_SA"][["ДО","value"]].rename(columns={"value":"Оснащены СА"})
    oper_kc = df[df["code"] == "ASUTP_KC_OPER"][["ДО","value"]].rename(columns={"value":"АСУ ТП в эксплуатации"})
    recon_kc = df[df["code"] == "ASUTP_KC_RECON"][["ДО","value"]].rename(columns={"value":"АСУ ТП требуют реконструкции"})
    
    kc_data = total_kc.merge(with_sa, on="ДО", how="outer") \
                      .merge(oper_kc, on="ДО", how="outer") \
                      .merge(recon_kc, on="ДО", how="outer") \
                      .fillna(0)
    
    if not kc_data.empty and (kc_data["Всего"] > 0).any():
        if "АСУ ТП в эксплуатации" in kc_data.columns and "АСУ ТП требуют реконструкции" in kc_data.columns:
            kc_data["Современные_raw"] = kc_data["АСУ ТП в эксплуатации"] - kc_data["АСУ ТП требуют реконструкции"]
            kc_data["Современные"] = kc_data["Современные_raw"].clip(lower=0)
            kc_data["Требуют реконструкции"] = kc_data["АСУ ТП требуют реконструкции"].clip(lower=0)
            # Оснащённые: если оснащены СА меньше, чем эксплуатация, используем эксплуатацию (как фактическое количество АСУ ТП)
            kc_data["Оснащены СА"] = kc_data[["Оснащены СА", "АСУ ТП в эксплуатации"]].max(axis=1)
        else:
            kc_data["Современные"] = kc_data["АСУ ТП в эксплуатации"]
            kc_data["Требуют реконструкции"] = kc_data["Оснащены СА"] - kc_data["Современные"]
        
        kc_data["Оснащены СА"] = kc_data["Оснащены СА"].clip(upper=kc_data["Всего"])
        kc_data["Современные"] = kc_data["Современные"].clip(upper=kc_data["Оснащены СА"])
        kc_data["Требуют реконструкции"] = (kc_data["Оснащены СА"] - kc_data["Современные"]).clip(lower=0)
        kc_data["Не оснащены"] = (kc_data["Всего"] - kc_data["Оснащены СА"]).clip(lower=0)
        
        if view_mode == "Общая круговая диаграмма":
            total_all = kc_data["Всего"].sum()
            modern_all = kc_data["Современные"].sum()
            recon_all = kc_data["Требуют реконструкции"].sum()
            no_sa_all = kc_data["Не оснащены"].sum()
            labels, values = [], []
            if modern_all > 0:
                labels.append("Современные (не требуют реконструкции)"); values.append(modern_all)
            if recon_all > 0:
                labels.append("Оснащены, требуют реконструкции"); values.append(recon_all)
            if no_sa_all > 0:
                labels.append("Не оснащены"); values.append(no_sa_all)
            if labels:
                fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.3)])
                fig.update_layout(title=f"Состояние КЦ в {selected_year} году (все ДО)")
                st.plotly_chart(fig, use_container_width=True)
        else:
            fig = go.Figure()
            if (kc_data["Современные"] > 0).any():
                fig.add_trace(go.Bar(name="Современные", x=kc_data["ДО"], y=kc_data["Современные"], marker_color="green"))
            if (kc_data["Требуют реконструкции"] > 0).any():
                fig.add_trace(go.Bar(name="Оснащены, требуют реконструкции", x=kc_data["ДО"], y=kc_data["Требуют реконструкции"], marker_color="orange"))
            if (kc_data["Не оснащены"] > 0).any():
                fig.add_trace(go.Bar(name="Не оснащены", x=kc_data["ДО"], y=kc_data["Не оснащены"], marker_color="red"))
            fig.update_layout(barmode="stack", title=f"Состояние КЦ по ДО ({selected_year})", yaxis_title="Количество КЦ")
            st.plotly_chart(fig, use_container_width=True)
        st.dataframe(kc_data, use_container_width=True)
    else:
        st.info("Нет данных по КЦ (нужны коды KC_TOTAL, KC_WITH_SA, ASUTP_KC_OPER, ASUTP_KC_RECON).")
    
    # ------------------------------------------------------------------
    # 3. ГРС
    # ------------------------------------------------------------------
    st.subheader("3. Газораспределительные станции (ГРС)")
    
    total_grs = df[df["code"] == "GRS_TOTAL"][["ДО","value"]].rename(columns={"value":"Всего"})
    with_sau_grs = df[df["code"] == "GRS_WITH_SAU"][["ДО","value"]].rename(columns={"value":"Оснащены САУ"})
    oper_grs = df[df["code"] == "SAU_GRS_OPER"][["ДО","value"]].rename(columns={"value":"САУ в эксплуатации"})
    recon_grs = df[df["code"] == "SAU_GRS_RECON"][["ДО","value"]].rename(columns={"value":"САУ требуют реконструкции"})
    
    grs_data = total_grs.merge(with_sau_grs, on="ДО", how="outer") \
                        .merge(oper_grs, on="ДО", how="outer") \
                        .merge(recon_grs, on="ДО", how="outer") \
                        .fillna(0)
    
    if not grs_data.empty and (grs_data["Всего"] > 0).any():
        if "САУ в эксплуатации" in grs_data.columns and "САУ требуют реконструкции" in grs_data.columns:
            grs_data["Современные_raw"] = grs_data["САУ в эксплуатации"] - grs_data["САУ требуют реконструкции"]
            grs_data["Современные"] = grs_data["Современные_raw"].clip(lower=0)
            grs_data["Требуют реконструкции"] = grs_data["САУ требуют реконструкции"].clip(lower=0)
            grs_data["Оснащены САУ"] = grs_data[["Оснащены САУ", "САУ в эксплуатации"]].max(axis=1)
        else:
            grs_data["Современные"] = grs_data["САУ в эксплуатации"]
            grs_data["Требуют реконструкции"] = grs_data["Оснащены САУ"] - grs_data["Современные"]
        
        grs_data["Оснащены САУ"] = grs_data["Оснащены САУ"].clip(upper=grs_data["Всего"])
        grs_data["Современные"] = grs_data["Современные"].clip(upper=grs_data["Оснащены САУ"])
        grs_data["Требуют реконструкции"] = (grs_data["Оснащены САУ"] - grs_data["Современные"]).clip(lower=0)
        grs_data["Не оснащены"] = (grs_data["Всего"] - grs_data["Оснащены САУ"]).clip(lower=0)
        
        if view_mode == "Общая круговая диаграмма":
            total_all = grs_data["Всего"].sum()
            modern_all = grs_data["Современные"].sum()
            recon_all = grs_data["Требуют реконструкции"].sum()
            no_sau_all = grs_data["Не оснащены"].sum()
            labels, values = [], []
            if modern_all > 0:
                labels.append("Современные (не требуют реконструкции)"); values.append(modern_all)
            if recon_all > 0:
                labels.append("Оснащены, требуют реконструкции"); values.append(recon_all)
            if no_sau_all > 0:
                labels.append("Не оснащены"); values.append(no_sau_all)
            if labels:
                fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.3)])
                fig.update_layout(title=f"Состояние ГРС в {selected_year} году (все ДО)")
                st.plotly_chart(fig, use_container_width=True)
        else:
            fig = go.Figure()
            if (grs_data["Современные"] > 0).any():
                fig.add_trace(go.Bar(name="Современные", x=grs_data["ДО"], y=grs_data["Современные"], marker_color="green"))
            if (grs_data["Требуют реконструкции"] > 0).any():
                fig.add_trace(go.Bar(name="Оснащены, требуют реконструкции", x=grs_data["ДО"], y=grs_data["Требуют реконструкции"], marker_color="orange"))
            if (grs_data["Не оснащены"] > 0).any():
                fig.add_trace(go.Bar(name="Не оснащены", x=grs_data["ДО"], y=grs_data["Не оснащены"], marker_color="red"))
            fig.update_layout(barmode="stack", title=f"Состояние ГРС по ДО ({selected_year})", yaxis_title="Количество ГРС")
            st.plotly_chart(fig, use_container_width=True)
        st.dataframe(grs_data, use_container_width=True)
    else:
        st.info("Нет данных по ГРС (нужны коды GRS_TOTAL, GRS_WITH_SAU, SAU_GRS_OPER, SAU_GRS_RECON).")
    
    # ------------------------------------------------------------------
    # 4. Магистральные газопроводы (МГ) – без изменений
    # ------------------------------------------------------------------
    st.subheader("4. Магистральные газопроводы (МГ)")
    
    mg_total = df[df["code"] == "MG_TOTAL"][["ДО","value"]].rename(columns={"value":"Всего, км"})
    mg_tm = df[df["code"] == "MG_WITH_TM"][["ДО","value"]].rename(columns={"value":"Телемех, км"})
    mg_need = df[df["code"] == "MG_NEED_TM"][["ДО","value"]].rename(columns={"value":"Требуется телемех, км"})
    mg_no_need = df[df["code"] == "MG_NO_NEED_TM"][["ДО","value"]].rename(columns={"value":"Не требуется, км"})
    
    mg_data = mg_total.merge(mg_tm, on="ДО", how="outer").fillna(0)
    if not mg_need.empty and not mg_no_need.empty:
        mg_data = mg_data.merge(mg_need, on="ДО", how="outer").merge(mg_no_need, on="ДО", how="outer").fillna(0)
    else:
        mg_without = df[df["code"] == "MG_WITHOUT_TM"][["ДО","value"]].rename(columns={"value":"Без телемеханики, км"})
        mg_data = mg_data.merge(mg_without, on="ДО", how="outer").fillna(0)
        mg_data["Требуется телемех, км"] = mg_data["Без телемеханики, км"]
        mg_data["Не требуется, км"] = 0
        st.caption("⚠️ Нет данных о разделении 'требуется/не требуется' для МГ. Показано: телемех и остальное (условно 'требуется').")
    
    if not mg_data.empty and (mg_data["Всего, км"] > 0).any():
        if view_mode == "Общая круговая диаграмма":
            total_all = mg_data["Всего, км"].sum()
            tm_all = mg_data["Телемех, км"].sum()
            need_all = mg_data["Требуется телемех, км"].sum()
            no_need_all = mg_data["Не требуется, км"].sum()
            labels, values = [], []
            if tm_all > 0:
                labels.append("Телемеханизировано"); values.append(tm_all)
            if need_all > 0:
                labels.append("Требуется телемеханика"); values.append(need_all)
            if no_need_all > 0:
                labels.append("Не требуется телемеханика"); values.append(no_need_all)
            if labels:
                fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.3)])
                fig.update_layout(title=f"Состояние МГ в {selected_year} году (все ДО)")
                st.plotly_chart(fig, use_container_width=True)
        else:
            fig = go.Figure()
            if (mg_data["Телемех, км"] > 0).any():
                fig.add_trace(go.Bar(name="Телемех", x=mg_data["ДО"], y=mg_data["Телемех, км"], marker_color="steelblue"))
            if (mg_data["Требуется телемех, км"] > 0).any():
                fig.add_trace(go.Bar(name="Требуется телемех", x=mg_data["ДО"], y=mg_data["Требуется телемех, км"], marker_color="red"))
            if (mg_data["Не требуется, км"] > 0).any():
                fig.add_trace(go.Bar(name="Не требуется", x=mg_data["ДО"], y=mg_data["Не требуется, км"], marker_color="gold"))
            fig.update_layout(barmode="stack", title=f"Состояние МГ по ДО ({selected_year})", yaxis_title="Километры")
            st.plotly_chart(fig, use_container_width=True)
        st.dataframe(mg_data, use_container_width=True)
    else:
        st.info("Нет данных по МГ (нужен код MG_TOTAL).")
        
        
#_______________КОНТРОЛЬ ЗАПОЛНЕНИЯ ФОРМ_______________________________
    st.header("Контроль заполнения формы")
    st.caption("Отмечает, для каких ДО и годов есть сохранённые данные.")
     
     # Получаем список всех ДО
    all_do = st.session_state.transgas_dict  # {name: id}
    do_names = sorted(all_do.keys())
     
     # Выбор годов (мультивыбор)
    current_year = datetime.now().year
    default_years = [current_year - 1, current_year]  # 2025, 2026
    available_years = sorted(set(db.get_available_years_for_all_do()))  # напишем функцию ниже
    if not available_years:
        available_years = default_years
    selected_years = st.multiselect(
        "Выберите годы для контроля",
        options=available_years,
        default=[y for y in default_years if y in available_years]
    )
     
    if not selected_years:
        st.info("Выберите хотя бы один год.")
        st.stop()
     
     # Получаем статус заполнения: для каждого ДО и года – есть ли данные
     # Сделаем запрос к БД: для каждого ДО и года считаем количество записей
    conn = sqlite3.connect(constants.DB_NAME)
    cur = conn.cursor()
     # Получаем все записи form_data (transgas_id, year)
    cur.execute("SELECT DISTINCT transgas_id, year FROM form_data")
    existing = cur.fetchall()  # list of (transgas_id, year)
    conn.close()
    
     # Строим множество для быстрой проверки
    existing_set = set(existing)
     
     # Формируем таблицу
    data = []
    for do_name in do_names:
        do_id = all_do[do_name]
        row = {"ДО": do_name}
        for year in selected_years:
            has_data = (do_id, year) in existing_set
            row[str(year)] = "✅" if has_data else "❌"
        data.append(row)
     
    df_status = pd.DataFrame(data)
     
     # Отображаем таблицу
    st.dataframe(df_status, use_container_width=True, hide_index=True)
     
     # Дополнительно: сводка по количеству ДО с данными
    st.subheader("Сводка")
    for year in selected_years:
        filled = df_status[df_status[str(year)] == "✅"].shape[0]
        total = len(do_names)
        st.metric(f"Заполнено ДО за {year}", f"{filled} из {total}", delta=f"{filled/total*100:.0f}%")
     

# ==================== Вкладка 11: Sunburst по агрегированным данным ====================
with tabs[11]:
    st.header("Агрегированный Sunburst по объектам автоматизации")
    st.caption("Интерактивная диаграмма: Год → Тип объекта → ДО → Состояние")
    
    try:
        import plotly.graph_objects as go
    except ImportError:
        st.error("Установите plotly: pip install plotly")
        st.stop()
    
    # Получение данных из БД (без изменений)
    conn = sqlite3.connect(constants.DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM form_data ORDER BY year DESC")
    years = [row[0] for row in cur.fetchall()]
    if not years:
        st.info("Нет данных. Заполните форму.")
        conn.close()
        st.stop()
    
    selected_year = st.selectbox("Год", options=years, index=0, key="agg_sunburst_year")
    
    cur.execute('''
        SELECT fd.transgas_id, i.code, i.name, i.unit, fd.value
        FROM form_data fd
        JOIN indicators i ON fd.indicator_id = i.id
        WHERE fd.year = ?
    ''', (selected_year,))
    rows = cur.fetchall()
    conn.close()
    
    if not rows:
        st.warning("Нет данных за выбранный год.")
        st.stop()
    
    df = pd.DataFrame(rows, columns=["transgas_id","code","name","unit","value"])
    df["ДО"] = df["transgas_id"].map(st.session_state.transgas_dict_rev)
    df = df.groupby(["ДО", "code"], as_index=False).agg({"value": "first", "name": "first", "unit": "first", "transgas_id": "first"})
    
    # ------------------------------------------------------------------
    # Функция для обработки одного типа объекта (ГПА, КЦ, ГРС)
    # ------------------------------------------------------------------
    def get_type_nodes(df, obj_type, total_code, with_code, oper_code, recon_code, categories):
        """Возвращает список узлов (словарей) для одного типа."""
        total_df = df[df["code"] == total_code][["ДО","value"]].rename(columns={"value":"Всего"})
        if total_df.empty:
            return []
        with_sau = df[df["code"] == with_code][["ДО","value"]].rename(columns={"value":"Оснащены"})
        oper = df[df["code"] == oper_code][["ДО","value"]].rename(columns={"value":"Операция"})
        recon = df[df["code"] == recon_code][["ДО","value"]].rename(columns={"value":"Реконструкция"})
        data = total_df.merge(with_sau, on="ДО", how="outer") \
                       .merge(oper, on="ДО", how="outer") \
                       .merge(recon, on="ДО", how="outer") \
                       .fillna(0)
        if "Операция" in data.columns and "Реконструкция" in data.columns:
            data["Современные"] = (data["Операция"] - data["Реконструкция"]).clip(lower=0)
            data["Требуют реконструкции"] = data["Реконструкция"].clip(lower=0)
            data["Оснащены"] = data[["Оснащены", "Операция"]].max(axis=1).clip(upper=data["Всего"])
        else:
            data["Современные"] = data["Операция"] if "Операция" in data else 0
            data["Требуют реконструкции"] = (data["Оснащены"] - data["Современные"]).clip(lower=0)
        data["Не оснащены"] = (data["Всего"] - data["Оснащены"]).clip(lower=0)
        
        nodes = []
        for _, row in data.iterrows():
            do = row["ДО"]
            if pd.isna(do):
                continue
            # Для каждого состояния добавляем узел, если значение > 0
            for cat in categories:
                val = row.get(cat, 0)
                if val > 0:
                    nodes.append({
                        "parent": obj_type,
                        "label": do,
                        "state": cat,
                        "value": val
                    })
        return nodes
    
    # ------------------------------------------------------------------
    # Собираем все узлы (листья)
    # ------------------------------------------------------------------
    leaf_nodes = []
    
    # ГПА
    leaf_nodes.extend(get_type_nodes(df, "ГПА", "GPA_TOTAL", "GPA_WITH_SAU", "SAU_GPA_OPER", "SAU_GPA_RECON",
                                     ["Современные", "Требуют реконструкции", "Не оснащены"]))
    # КЦ
    leaf_nodes.extend(get_type_nodes(df, "КЦ", "KC_TOTAL", "KC_WITH_SA", "ASUTP_KC_OPER", "ASUTP_KC_RECON",
                                     ["Современные", "Требуют реконструкции", "Не оснащены"]))
    # ГРС
    leaf_nodes.extend(get_type_nodes(df, "ГРС", "GRS_TOTAL", "GRS_WITH_SAU", "SAU_GRS_OPER", "SAU_GRS_RECON",
                                     ["Современные", "Требуют реконструкции", "Не оснащены"]))
    
    # МГ – обрабатываем отдельно
    mg_total = df[df["code"] == "MG_TOTAL"][["ДО","value"]].rename(columns={"value":"Всего"})
    if not mg_total.empty:
        mg_tm = df[df["code"] == "MG_WITH_TM"][["ДО","value"]].rename(columns={"value":"Телемех"})
        mg_need = df[df["code"] == "MG_NEED_TM"][["ДО","value"]].rename(columns={"value":"Требуется"})
        mg_no_need = df[df["code"] == "MG_NO_NEED_TM"][["ДО","value"]].rename(columns={"value":"Не требуется"})
        mg_data = mg_total.merge(mg_tm, on="ДО", how="outer").fillna(0)
        if not mg_need.empty and not mg_no_need.empty:
            mg_data = mg_data.merge(mg_need, on="ДО", how="outer").merge(mg_no_need, on="ДО", how="outer").fillna(0)
        else:
            mg_without = df[df["code"] == "MG_WITHOUT_TM"][["ДО","value"]].rename(columns={"value":"Без телемех"})
            mg_data = mg_data.merge(mg_without, on="ДО", how="outer").fillna(0)
            mg_data["Требуется"] = mg_data["Без телемех"]
            mg_data["Не требуется"] = 0
        for _, row in mg_data.iterrows():
            do = row["ДО"]
            if pd.isna(do):
                continue
            if row["Телемех"] > 0:
                leaf_nodes.append({"parent": "МГ", "label": do, "state": "Телемех", "value": row["Телемех"]})
            if row["Требуется"] > 0:
                leaf_nodes.append({"parent": "МГ", "label": do, "state": "Требуется телемеханика", "value": row["Требуется"]})
            if row["Не требуется"] > 0:
                leaf_nodes.append({"parent": "МГ", "label": do, "state": "Не требуется телемеханика", "value": row["Не требуется"]})
    
    if not leaf_nodes:
        st.error("Нет данных для построения sunburst.")
        st.stop()
    
    # ------------------------------------------------------------------
    # Построение полного списка узлов с id
    # ------------------------------------------------------------------
    nodes = []
    root_id = "root"
    nodes.append({"id": root_id, "parent": "", "label": f"ПАО Газпром, {selected_year} г.", "value": 0})
    
    # Узлы типов объектов
    type_ids = {}
    for t in ["ГПА", "КЦ", "ГРС", "МГ"]:
        type_id = f"type_{t}"
        type_ids[t] = type_id
        nodes.append({"id": type_id, "parent": root_id, "label": t, "value": 0})
    
    # Узлы ДО и состояний
    for item in leaf_nodes:
        type_name = item["parent"]
        do_label = item["label"]
        state_label = item["state"]
        val = item["value"]
        
        # Узел ДО
        do_id = f"do_{type_name}_{do_label}"
        if not any(n["id"] == do_id for n in nodes):
            nodes.append({"id": do_id, "parent": type_ids[type_name], "label": do_label, "value": 0})
        
        # Узел состояния (лист)
        state_id = f"state_{type_name}_{do_label}_{state_label}"
        nodes.append({"id": state_id, "parent": do_id, "label": state_label, "value": val})
    
    # Вычисляем значения родителей снизу вверх
    # Создаём словарь для быстрого доступа
    node_dict = {n["id"]: n for n in nodes}
    # Сначала обнуляем все значения родителей (листья уже имеют свои значения)
    for node in nodes:
        if node["parent"]:  # не корень
            # Для не-листьев пока 0, потом накопим
            if not any(n["parent"] == node["id"] for n in nodes):  # если нет детей, это лист – оставляем значение
                pass
            else:
                node["value"] = 0
    # Накопление: проходим по листьям и добавляем их значения к родителям
    for node in nodes:
        if node["parent"] and node["value"] != 0:
            parent_id = node["parent"]
            while parent_id:
                parent = node_dict.get(parent_id)
                if parent:
                    parent["value"] += node["value"]
                    parent_id = parent["parent"]
                else:
                    break
    
    # Удаляем узлы с нулевым значением, кроме корня
    filtered_nodes = [node for node in nodes if node["value"] > 0 or node["id"] == root_id]
    
    # Строим sunburst
    df_sun = pd.DataFrame(filtered_nodes)
    fig = go.Figure(go.Sunburst(
        ids=df_sun["id"],
        labels=df_sun["label"],
        parents=df_sun["parent"],
        values=df_sun["value"],
        branchvalues="total",
        hovertemplate='<b>%{label}</b><br>Значение: %{value:.3f}<extra></extra>'
    ))
    fig.update_layout(
        title=f"Агрегированные данные за {selected_year} год",
        margin=dict(t=50, l=0, r=0, b=0)
    )
    st.plotly_chart(fig, use_container_width=True)

    # Опционально: показать отладочную таблицу
    with st.expander("Показать узлы sunburst"):
        st.dataframe(df_sun)

# ==================== Вкладка 12: Sunburst по типам объектов ====================
with tabs[12]:
    st.header("Диаграммы по типам объектов")
    st.caption("Отдельные диаграммы для ГПА, КЦ, ГРС, МГ")

    try:
        import plotly.graph_objects as go
    except ImportError:
        st.error("Установите plotly: pip install plotly")
        st.stop()

    # Получение данных из БД
    conn = sqlite3.connect(constants.DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM form_data ORDER BY year DESC")
    years = [row[0] for row in cur.fetchall()]
    if not years:
        st.info("Нет данных. Заполните форму.")
        conn.close()
        st.stop()

    selected_year = st.selectbox("Год", options=years, index=0, key="sunburst_by_type_year")

    cur.execute('''
        SELECT fd.transgas_id, i.code, i.name, i.unit, fd.value
        FROM form_data fd
        JOIN indicators i ON fd.indicator_id = i.id
        WHERE fd.year = ?
    ''', (selected_year,))
    rows = cur.fetchall()
    conn.close()

    if not rows:
        st.warning("Нет данных за выбранный год.")
        st.stop()

    df = pd.DataFrame(rows, columns=["transgas_id", "code", "name", "unit", "value"])
    df["ДО"] = df["transgas_id"].map(st.session_state.transgas_dict_rev)
    df = df.groupby(["ДО", "code"], as_index=False).agg(
        {"value": "first", "name": "first", "unit": "first", "transgas_id": "first"})


    # ------------------------------------------------------------------
    # Функция построения sunburst для одного типа объекта (ГПА, КЦ, ГРС)
    # ------------------------------------------------------------------
    def build_sunburst_for_type(df, obj_type, categories, codes):
        total_df = df[df["code"] == codes["total"]][["ДО", "value"]].rename(columns={"value": "Всего"})
        if total_df.empty:
            return None

        with_sau = df[df["code"] == codes.get("with_sau", "")][["ДО", "value"]].rename(columns={"value": "Оснащены"})
        oper = df[df["code"] == codes.get("oper", "")][["ДО", "value"]].rename(columns={"value": "Операция"})
        recon = df[df["code"] == codes.get("recon", "")][["ДО", "value"]].rename(columns={"value": "Реконструкция"})

        data = total_df.merge(with_sau, on="ДО", how="outer") \
            .merge(oper, on="ДО", how="outer") \
            .merge(recon, on="ДО", how="outer") \
            .fillna(0)

        if "Операция" in data.columns and "Реконструкция" in data.columns:
            data["Современные"] = (data["Операция"] - data["Реконструкция"]).clip(lower=0)
            data["Требуют реконструкции"] = data["Реконструкция"].clip(lower=0)
            data["Оснащены"] = data[["Оснащены", "Операция"]].max(axis=1).clip(upper=data["Всего"])
        else:
            data["Современные"] = data["Операция"] if "Операция" in data else 0
            data["Требуют реконструкции"] = (data["Оснащены"] - data["Современные"]).clip(lower=0)
        data["Не оснащены"] = (data["Всего"] - data["Оснащены"]).clip(lower=0)

        nodes = []
        root_id = f"root_{obj_type}"
        nodes.append({"id": root_id, "parent": "", "label": obj_type, "value": 0})

        for _, row in data.iterrows():
            do = row["ДО"]
            if pd.isna(do):
                continue
            do_id = f"do_{obj_type}_{do}"
            nodes.append({"id": do_id, "parent": root_id, "label": do, "value": 0})
            for cat in categories:
                val = row.get(cat, 0)
                if val > 0:
                    state_id = f"state_{obj_type}_{do}_{cat}"
                    nodes.append({"id": state_id, "parent": do_id, "label": cat, "value": val})

        node_dict = {n["id"]: n for n in nodes}

        # Рекурсивное накопление значений вверх по цепочке родителей
        def accumulate_up(node_id, value):
            node = node_dict.get(node_id)
            if not node:
                return
            node["value"] += value
            if node["parent"]:
                accumulate_up(node["parent"], value)

        # Для каждого листа (узла состояния) добавляем его значение ко всем предкам
        for node in nodes:
            # Проверяем, является ли узел листом (нет детей)
            has_children = any(n["parent"] == node["id"] for n in nodes)
            if not has_children and node["value"] != 0:
                accumulate_up(node["parent"], node["value"])

        # Удаляем узлы с нулевым значением, кроме корня
        filtered_nodes = [node for node in nodes if node["value"] > 0 or node["id"] == root_id]
        if not filtered_nodes:
            return None

        df_sun = pd.DataFrame(filtered_nodes)
        fig = go.Figure(go.Sunburst(
            ids=df_sun["id"],
            labels=df_sun["label"],
            parents=df_sun["parent"],
            values=df_sun["value"],
            branchvalues="total",
            hovertemplate='<b>%{label}</b><br>Значение: %{value:.3f}<extra></extra>'
        ))
        fig.update_layout(margin=dict(t=30, l=0, r=0, b=0))
        return fig


    # ------------------------------------------------------------------
    # Функция построения sunburst для МГ
    # ------------------------------------------------------------------
    def build_sunburst_for_mg(df):
        total_mg = df[df["code"] == "MG_TOTAL"][["ДО", "value"]].rename(columns={"value": "Всего"})
        if total_mg.empty:
            return None

        mg_tm = df[df["code"] == "MG_WITH_TM"][["ДО", "value"]].rename(columns={"value": "Телемех"})
        mg_need = df[df["code"] == "MG_NEED_TM"][["ДО", "value"]].rename(columns={"value": "Требуется"})
        mg_no_need = df[df["code"] == "MG_NO_NEED_TM"][["ДО", "value"]].rename(columns={"value": "Не требуется"})

        mg_data = total_mg.merge(mg_tm, on="ДО", how="outer").fillna(0)
        if not mg_need.empty and not mg_no_need.empty:
            mg_data = mg_data.merge(mg_need, on="ДО", how="outer").merge(mg_no_need, on="ДО", how="outer").fillna(0)
        else:
            mg_without = df[df["code"] == "MG_WITHOUT_TM"][["ДО", "value"]].rename(columns={"value": "Без телемех"})
            mg_data = mg_data.merge(mg_without, on="ДО", how="outer").fillna(0)
            mg_data["Требуется"] = mg_data["Без телемех"]
            mg_data["Не требуется"] = 0

        nodes = []
        root_id = "root_МГ"
        nodes.append({"id": root_id, "parent": "", "label": "МГ", "value": 0})

        for _, row in mg_data.iterrows():
            do = row["ДО"]
            if pd.isna(do):
                continue
            do_id = f"do_МГ_{do}"
            nodes.append({"id": do_id, "parent": root_id, "label": do, "value": 0})
            for cat, val in [("Телемех", row["Телемех"]), ("Требуется телемеханика", row["Требуется"]),
                             ("Не требуется телемеханика", row["Не требуется"])]:
                if val > 0:
                    state_id = f"state_МГ_{do}_{cat}"
                    nodes.append({"id": state_id, "parent": do_id, "label": cat, "value": val})

        node_dict = {n["id"]: n for n in nodes}

        def accumulate_up(node_id, value):
            node = node_dict.get(node_id)
            if not node:
                return
            node["value"] += value
            if node["parent"]:
                accumulate_up(node["parent"], value)

        for node in nodes:
            has_children = any(n["parent"] == node["id"] for n in nodes)
            if not has_children and node["value"] != 0:
                accumulate_up(node["parent"], node["value"])

        filtered_nodes = [node for node in nodes if node["value"] > 0 or node["id"] == root_id]
        if not filtered_nodes:
            return None

        df_sun = pd.DataFrame(filtered_nodes)
        fig = go.Figure(go.Sunburst(
            ids=df_sun["id"],
            labels=df_sun["label"],
            parents=df_sun["parent"],
            values=df_sun["value"],
            branchvalues="total",
            hovertemplate='<b>%{label}</b><br>Значение: %{value:.3f}<extra></extra>'
        ))
        fig.update_layout(margin=dict(t=30, l=0, r=0, b=0))
        return fig


    # ------------------------------------------------------------------
    # Построение диаграмм
    # ------------------------------------------------------------------
    gpa_fig = build_sunburst_for_type(
        df, "ГПА",
        ["Современные", "Требуют реконструкции", "Не оснащены"],
        {"total": "GPA_TOTAL", "with_sau": "GPA_WITH_SAU", "oper": "SAU_GPA_OPER", "recon": "SAU_GPA_RECON"}
    )
    kc_fig = build_sunburst_for_type(
        df, "КЦ",
        ["Современные", "Требуют реконструкции", "Не оснащены"],
        {"total": "KC_TOTAL", "with_sau": "KC_WITH_SA", "oper": "ASUTP_KC_OPER", "recon": "ASUTP_KC_RECON"}
    )
    grs_fig = build_sunburst_for_type(
        df, "ГРС",
        ["Современные", "Требуют реконструкции", "Не оснащены"],
        {"total": "GRS_TOTAL", "with_sau": "GRS_WITH_SAU", "oper": "SAU_GRS_OPER", "recon": "SAU_GRS_RECON"}
    )
    mg_fig = build_sunburst_for_mg(df)

    # Отображение в сетке 2x2
    col1, col2 = st.columns(2)
    with col1:
        if gpa_fig:
            st.plotly_chart(gpa_fig, use_container_width=True)
        else:
            st.info("Нет данных по ГПА")
    with col2:
        if kc_fig:
            st.plotly_chart(kc_fig, use_container_width=True)
        else:
            st.info("Нет данных по КЦ")

    col3, col4 = st.columns(2)
    with col3:
        if grs_fig:
            st.plotly_chart(grs_fig, use_container_width=True)
        else:
            st.info("Нет данных по ГРС")
    with col4:
        if mg_fig:
            st.plotly_chart(mg_fig, use_container_width=True)
        else:
            st.info("Нет данных по МГ")

# ==================== Вкладка 13: Лепестковые диаграммы (радар) ====================
with tabs[13]:
    st.header("Лепестковые диаграммы (радар)")
    st.caption("Сравнение показателей по ДО")

    try:
        import plotly.graph_objects as go
    except ImportError:
        st.error("Установите plotly: pip install plotly")
        st.stop()

    # Получение данных из БД
    conn = sqlite3.connect(constants.DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM form_data ORDER BY year DESC")
    years = [row[0] for row in cur.fetchall()]
    if not years:
        st.info("Нет данных. Заполните форму.")
        conn.close()
        st.stop()

    selected_year = st.selectbox("Год", options=years, index=0, key="radar_year")

    cur.execute('''
         SELECT fd.transgas_id, i.code, i.name, i.unit, fd.value
         FROM form_data fd
         JOIN indicators i ON fd.indicator_id = i.id
         WHERE fd.year = ?
     ''', (selected_year,))
    rows = cur.fetchall()
    conn.close()

    if not rows:
        st.warning("Нет данных за выбранный год.")
        st.stop()

    df = pd.DataFrame(rows, columns=["transgas_id", "code", "name", "unit", "value"])
    df["ДО"] = df["transgas_id"].map(st.session_state.transgas_dict_rev)
    df = df.groupby(["ДО", "code"], as_index=False).agg(
        {"value": "first", "name": "first", "unit": "first", "transgas_id": "first"})


    # ------------------------------------------------------------------
    # Вспомогательные функции для сбора данных
    # ------------------------------------------------------------------
    def get_gpa_data(df):
        total = df[df["code"] == "GPA_TOTAL"][["ДО", "value"]].rename(columns={"value": "Всего"})
        with_sau = df[df["code"] == "GPA_WITH_SAU"][["ДО", "value"]].rename(columns={"value": "Оснащены"})
        oper = df[df["code"] == "SAU_GPA_OPER"][["ДО", "value"]].rename(columns={"value": "Операция"})
        recon = df[df["code"] == "SAU_GPA_RECON"][["ДО", "value"]].rename(columns={"value": "Реконструкция"})
        data = total.merge(with_sau, on="ДО", how="outer") \
            .merge(oper, on="ДО", how="outer") \
            .merge(recon, on="ДО", how="outer") \
            .fillna(0)
        if "Операция" in data.columns and "Реконструкция" in data.columns:
            data["Современные"] = (data["Операция"] - data["Реконструкция"]).clip(lower=0)
            data["Требуют реконструкции"] = data["Реконструкция"].clip(lower=0)
            data["Оснащены"] = data[["Оснащены", "Операция"]].max(axis=1).clip(upper=data["Всего"])
        else:
            data["Современные"] = data["Операция"] if "Операция" in data else 0
            data["Требуют реконструкции"] = (data["Оснащены"] - data["Современные"]).clip(lower=0)
        data["Не оснащены"] = (data["Всего"] - data["Оснащены"]).clip(lower=0)
        data["Автоматизация, %"] = (data["Оснащены"] / data["Всего"] * 100).fillna(0)
        data["Современные, %"] = (data["Современные"] / data["Всего"] * 100).fillna(0)
        data["Требуют реконструкции, %"] = (data["Требуют реконструкции"] / data["Всего"] * 100).fillna(0)
        return data


    def get_kc_data(df):
        total = df[df["code"] == "KC_TOTAL"][["ДО", "value"]].rename(columns={"value": "Всего"})
        with_sa = df[df["code"] == "KC_WITH_SA"][["ДО", "value"]].rename(columns={"value": "Оснащены"})
        oper = df[df["code"] == "ASUTP_KC_OPER"][["ДО", "value"]].rename(columns={"value": "Операция"})
        recon = df[df["code"] == "ASUTP_KC_RECON"][["ДО", "value"]].rename(columns={"value": "Реконструкция"})
        data = total.merge(with_sa, on="ДО", how="outer") \
            .merge(oper, on="ДО", how="outer") \
            .merge(recon, on="ДО", how="outer") \
            .fillna(0)
        if "Операция" in data.columns and "Реконструкция" in data.columns:
            data["Современные"] = (data["Операция"] - data["Реконструкция"]).clip(lower=0)
            data["Требуют реконструкции"] = data["Реконструкция"].clip(lower=0)
            data["Оснащены"] = data[["Оснащены", "Операция"]].max(axis=1).clip(upper=data["Всего"])
        else:
            data["Современные"] = data["Операция"] if "Операция" in data else 0
            data["Требуют реконструкции"] = (data["Оснащены"] - data["Современные"]).clip(lower=0)
        data["Не оснащены"] = (data["Всего"] - data["Оснащены"]).clip(lower=0)
        data["Автоматизация, %"] = (data["Оснащены"] / data["Всего"] * 100).fillna(0)
        data["Современные, %"] = (data["Современные"] / data["Всего"] * 100).fillna(0)
        data["Требуют реконструкции, %"] = (data["Требуют реконструкции"] / data["Всего"] * 100).fillna(0)
        return data


    def get_grs_data(df):
        total = df[df["code"] == "GRS_TOTAL"][["ДО", "value"]].rename(columns={"value": "Всего"})
        with_sau = df[df["code"] == "GRS_WITH_SAU"][["ДО", "value"]].rename(columns={"value": "Оснащены"})
        oper = df[df["code"] == "SAU_GRS_OPER"][["ДО", "value"]].rename(columns={"value": "Операция"})
        recon = df[df["code"] == "SAU_GRS_RECON"][["ДО", "value"]].rename(columns={"value": "Реконструкция"})
        data = total.merge(with_sau, on="ДО", how="outer") \
            .merge(oper, on="ДО", how="outer") \
            .merge(recon, on="ДО", how="outer") \
            .fillna(0)
        if "Операция" in data.columns and "Реконструкция" in data.columns:
            data["Современные"] = (data["Операция"] - data["Реконструкция"]).clip(lower=0)
            data["Требуют реконструкции"] = data["Реконструкция"].clip(lower=0)
            data["Оснащены"] = data[["Оснащены", "Операция"]].max(axis=1).clip(upper=data["Всего"])
        else:
            data["Современные"] = data["Операция"] if "Операция" in data else 0
            data["Требуют реконструкции"] = (data["Оснащены"] - data["Современные"]).clip(lower=0)
        data["Не оснащены"] = (data["Всего"] - data["Оснащены"]).clip(lower=0)
        data["Автоматизация, %"] = (data["Оснащены"] / data["Всего"] * 100).fillna(0)
        data["Современные, %"] = (data["Современные"] / data["Всего"] * 100).fillna(0)
        data["Требуют реконструкции, %"] = (data["Требуют реконструкции"] / data["Всего"] * 100).fillna(0)
        return data


    def get_mg_data(df):
        total = df[df["code"] == "MG_TOTAL"][["ДО", "value"]].rename(columns={"value": "Всего"})
        tm = df[df["code"] == "MG_WITH_TM"][["ДО", "value"]].rename(columns={"value": "Телемех"})
        need = df[df["code"] == "MG_NEED_TM"][["ДО", "value"]].rename(columns={"value": "Требуется"})
        no_need = df[df["code"] == "MG_NO_NEED_TM"][["ДО", "value"]].rename(columns={"value": "Не требуется"})
        data = total.merge(tm, on="ДО", how="outer").fillna(0)
        if not need.empty and not no_need.empty:
            data = data.merge(need, on="ДО", how="outer").merge(no_need, on="ДО", how="outer").fillna(0)
        else:
            without = df[df["code"] == "MG_WITHOUT_TM"][["ДО", "value"]].rename(columns={"value": "Без телемех"})
            data = data.merge(without, on="ДО", how="outer").fillna(0)
            data["Требуется"] = data["Без телемех"]
            data["Не требуется"] = 0
        data["Телемех, %"] = (data["Телемех"] / data["Всего"] * 100).fillna(0)
        data["Требуется телемеханика, %"] = (data["Требуется"] / data["Всего"] * 100).fillna(0)
        data["Не требуется телемеханика, %"] = (data["Не требуется"] / data["Всего"] * 100).fillna(0)
        return data


    # ------------------------------------------------------------------
    # Выбор объекта и показателей
    # ------------------------------------------------------------------
    obj_type = st.selectbox("Тип объекта", ["ГПА", "КЦ", "ГРС", "МГ"], key="radar_obj")

    if obj_type == "ГПА":
        data = get_gpa_data(df)
        available_metrics = ["Автоматизация, %", "Современные, %", "Требуют реконструкции, %", "Не оснащены, %"]
    elif obj_type == "КЦ":
        data = get_kc_data(df)
        available_metrics = ["Автоматизация, %", "Современные, %", "Требуют реконструкции, %", "Не оснащены, %"]
    elif obj_type == "ГРС":
        data = get_grs_data(df)
        available_metrics = ["Автоматизация, %", "Современные, %", "Требуют реконструкции, %", "Не оснащены, %"]
    else:  # МГ
        data = get_mg_data(df)
        available_metrics = ["Телемех, %", "Требуется телемеханика, %", "Не требуется телемеханика, %"]

    if data.empty or data["Всего"].sum() == 0:
        st.warning(f"Нет данных по {obj_type} за выбранный год.")
        st.stop()

    # Выбор показателей для отображения (мультивыбор)
    selected_metrics = st.multiselect("Выберите показатели для отображения", available_metrics,
                                      default=available_metrics[:2])
    if not selected_metrics:
        st.info("Выберите хотя бы один показатель.")
        st.stop()

    # Подготовка данных: оси - ДО
    dos = data["ДО"].tolist()
    # Строим фигуру
    fig = go.Figure()
    for metric in selected_metrics:
        values = data[metric].tolist()
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=dos,
            fill='toself',
            name=metric,
            line=dict(width=2),
            opacity=0.7
        ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                tickvals=[0, 20, 40, 60, 80, 100],
                tickfont = dict(color='black', size=12)

            )
        ),
        title=f"{obj_type} – сравнение по ДО ({selected_year} г.)",
        legend_title="Показатель",
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
        height=650,  # ← высота графика
        width=850  # ← ширина графика
    )

    st.plotly_chart(fig, use_container_width=True)

    # Дополнительно: таблица с данными
    with st.expander("Показать таблицу данных"):
        st.dataframe(data[["ДО"] + selected_metrics], use_container_width=True)

# ==================== Вкладка 14: Управление данными ====================
# Добавьте название "🗑️ Управление данными" в список tabs = st.tabs([...])
# и используйте with tabs[14]: (если это 15-я вкладка, индекс 14)
with tabs[14]:
    st.header("🗑️ Управление данными")
    st.caption("Просмотр и удаление записей из базы данных")

    # Выбор таблицы
    table_options = ["form_data", "automation_data", "assessment_history"]
    selected_table = st.selectbox("Выберите таблицу", table_options, key="delete_table_select")

    # Подключение к БД
    conn = sqlite3.connect(constants.DB_NAME)

    # Формируем запрос в зависимости от выбранной таблицы
    if selected_table == "form_data":
        query = '''
            SELECT fd.id, t.name as ДО, fd.year, i.name as Показатель, fd.value, fd.comment
            FROM form_data fd
            JOIN transgas t ON fd.transgas_id = t.id
            JOIN indicators i ON fd.indicator_id = i.id
            ORDER BY fd.id DESC
        '''
        df = pd.read_sql(query, conn)
        id_column = "id"
        display_cols = ["id", "ДО", "year", "Показатель", "value", "comment"]

    elif selected_table == "automation_data":
        query = '''
            SELECT ad.id, t.name as ДО, ad.system_type, ad.level1, ad.level2, ad.level3, ad.value, ad.year, ad.comment
            FROM automation_data ad
            JOIN transgas t ON ad.transgas_id = t.id
            ORDER BY ad.id DESC
        '''
        df = pd.read_sql(query, conn)
        id_column = "id"
        display_cols = ["id", "ДО", "system_type", "level3", "value", "year", "comment"]

    else:  # assessment_history
        query = '''
            SELECT ah.id, t.name as ДО, kc.name as КЦ, ah.date, ah.q_total, ah.comment
            FROM assessment_history ah
            JOIN kc ON ah.kc_id = kc.id
            JOIN lpu ON kc.lpu_id = lpu.id
            JOIN transgas t ON lpu.transgas_id = t.id
            ORDER BY ah.id DESC
        '''
        df = pd.read_sql(query, conn)
        id_column = "id"
        display_cols = ["id", "ДО", "КЦ", "date", "q_total", "comment"]

    conn.close()

    if df.empty:
        st.info("Нет данных в выбранной таблице")
        st.stop()

    # Отображение таблицы
    st.subheader(f"📋 Данные таблицы '{selected_table}'")
    st.dataframe(df[display_cols], use_container_width=True)

    st.divider()

    # ========== УДАЛЕНИЕ ЗАПИСЕЙ ==========
    st.subheader("🗑️ Удаление записей")

    # Показываем ID записей для выбора
    st.write("**Выберите ID записей для удаления:**")

    # Получаем список всех ID
    all_ids = df[id_column].tolist()

    # Мультивыбор ID
    selected_ids = st.multiselect(
        "ID записей для удаления",
        options=all_ids,
        default=[],
        help="Выберите один или несколько ID"
    )

    if selected_ids:
        # Показываем preview выбранных записей
        st.write("**Вы выбрали для удаления:**")
        preview_df = df[df[id_column].isin(selected_ids)][display_cols]
        st.dataframe(preview_df, use_container_width=True)

        st.warning(f"⚠️ Вы выбрали {len(selected_ids)} записей. Удаление необратимо!")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🗑️ УДАЛИТЬ ВЫБРАННЫЕ", type="primary"):
                conn = sqlite3.connect(constants.DB_NAME)
                cursor = conn.cursor()

                # Формируем запрос с placeholders
                placeholders = ','.join('?' * len(selected_ids))
                cursor.execute(f"DELETE FROM {selected_table} WHERE id IN ({placeholders})", selected_ids)
                conn.commit()
                conn.close()

                st.success(f"✅ Удалено {len(selected_ids)} записей (ID: {selected_ids})")
                st.rerun()

        with col2:
            if st.button("❌ Очистить выбор"):
                st.rerun()
    else:
        st.info("Выберите ID записей для удаления")