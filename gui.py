# -*- coding: utf-8 -*-
"""
Created on Tue Mar  3 15:32:32 2026

@author: andre
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.font import Font
from datetime import datetime
import sys
import csv

# Попытка импорта matplotlib для графиков (необязательно)
try:
    import matplotlib
    matplotlib.use('TkAgg')
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

from constants import NORMATIVES
import database as db
from calculation import compute_indicators, generate_detailed_report, RUS_NAMES

# ---------- Класс всплывающей подсказки ----------
class ToolTip:
    """Простая всплывающая подсказка для виджетов."""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind('<Enter>', self.show_tip)
        widget.bind('<Leave>', self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window or not self.text:
            return
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                         background="#ffffe0", relief=tk.SOLID, borderwidth=1,
                         font=("tahoma", "10", "normal"))
        label.pack()

    def hide_tip(self, event=None):
        if self.tip_window:
            self.tip_window.destroy()
        self.tip_window = None

# ---------- Основной класс приложения ----------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Оценка деградации АСУ ТП КЦ')
        self.geometry('900x800')
        self.resizable(True, True)

        self.current_transgas_id = None
        self.current_lpu_id = None
        self.current_kc_id = None

        # Для хранения последних результатов
        self.last_input_data = None
        self.last_results = None

        self.create_widgets()
        self.load_transgas()

    def create_widgets(self):
        # Главный контейнер с вкладками
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Вкладка 1: Ввод данных
        self.tab_input = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_input, text='Ввод данных')
        self.setup_tab_input()

        # Вкладка 2: Детали расчёта
        self.tab_details = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_details, text='Детали расчёта')
        self.setup_tab_details()

        # Вкладка 3: Графики
        self.tab_charts = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_charts, text='Графики')
        self.setup_tab_charts()

        # Вкладка 4: История
        self.tab_history = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_history, text='История')
        self.setup_tab_history()

    def setup_tab_input(self):
        frame = self.tab_input
        
        
        
        
        
        
        # Выбор объекта
        choice_frame = ttk.LabelFrame(frame, text='Выбор объекта', padding='5')
        choice_frame.pack(fill=tk.X, pady=5)

        ttk.Label(choice_frame, text='ДО:').grid(row=0, column=0, sticky=tk.W, padx=5)
        self.combo_transgas = ttk.Combobox(choice_frame, state='readonly', width=30)
        self.combo_transgas.grid(row=0, column=1, padx=5, pady=2)
        self.combo_transgas.bind('<<ComboboxSelected>>', self.on_transgas_selected)
        ToolTip(self.combo_transgas, "Выберите предприятие")

        ttk.Label(choice_frame, text='ЛПУ:').grid(row=1, column=0, sticky=tk.W, padx=5)
        self.combo_lpu = ttk.Combobox(choice_frame, state='readonly', width=30)
        self.combo_lpu.grid(row=1, column=1, padx=5, pady=2)
        self.combo_lpu.bind('<<ComboboxSelected>>', self.on_lpu_selected)
        ToolTip(self.combo_lpu, "Выберите ЛПУ")

        ttk.Label(choice_frame, text='КЦ:').grid(row=2, column=0, sticky=tk.W, padx=5)
        self.combo_kc = ttk.Combobox(choice_frame, state='readonly', width=30)
        self.combo_kc.grid(row=2, column=1, padx=5, pady=2)
        self.combo_kc.bind('<<ComboboxSelected>>', self.on_kc_selected)
        ToolTip(self.combo_kc, "Выберите компрессорный цех")

        # Поля ввода
        data_frame = ttk.LabelFrame(frame, text='Параметры оценки', padding='5')
        data_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        entries = [
            ('Год ввода в эксплуатацию:', 'year_commission'),
            ('Плановое время работы за год (ч):', 't_plan'),
            ('Фактическое время доступности (ч):', 't_available'),
            ('Количество отказов:', 'n_failures'),
            ('Количество отклонений параметров:', 'n_deviation'),
            ('Доля аномальных измерений (%):', 'p_anomaly_percent'),
            ('Количество успешных команд:', 'k_success'),
            ('Общее количество команд:', 'k_total'),
        ]
        ball_entries = [
            ('ПО (статус ОС):', 'po1'),
            ('ПО (статус SCADA):', 'po2'),
            ('ПО (обновления):', 'po3'),
            ('Кибер (сегментация сети):', 'kib1'),
            ('Кибер (средства защиты):', 'kib2'),
            ('Кибер (обновления безопасности):', 'kib3'),
            ('Ресурс (достаточность ЗИП):', 'res1'),
            ('Ресурс (доступность компонентов):', 'res2'),
        ]
        
        ball_tooltips = {
            'po1': 'Статус операционной системы\n'
                   '0.0 — Современная, поддерживаемая ОС (Windows Server 2022, RHEL 9)\n'
                   '0.5 — Устаревшая, но с расширенной поддержкой (Windows 10, Server 2016)\n'
                   '1.0 — Неподдерживаемая ОС (Windows XP, Server 2003)',
            'po2': 'Статус SCADA-платформы\n'
                   '0.0 — Актуальная версия, есть техподдержка\n'
                   '0.5 — Устаревшая версия, но есть платная поддержка\n'
                   '1.0 — Снята с поддержки, обновлений нет',
            'po3': 'Наличие обновлений и патчей\n'
                   '0.0 — Обновления регулярно (не реже 1 раза в год)\n'
                   '0.5 — Обновлений нет более 3 лет, но инцидентов не было\n'
                   '1.0 — Обновлений нет более 5 лет или невозможны',
            'kib1': 'Сегментация сети\n'
                    '0.0 — Сеть АСУ ТП отделена от корпоративной (ICS-сегментация)\n'
                    '0.5 — Общая сеть, но есть межсетевой экран с ограничениями\n'
                    '1.0 — Сети не разделены, плоская сеть',
            'kib2': 'Наличие средств защиты\n'
                    '0.0 — Специализированные средства (МЭ для пром. протоколов, IDS)\n'
                    '0.5 — Базовый МЭ и антивирусы на серверах/АРМ\n'
                    '1.0 — Средства защиты отсутствуют',
            'kib3': 'Политика обновлений безопасности\n'
                    '0.0 — Обновления в регламентные окна\n'
                    '0.5 — Нерегулярно, только при критической необходимости\n'
                    '1.0 — Обновления не устанавливаются (риск нарушения техпроцесса)',
            'res1': 'Достаточность ЗИП (запасных частей)\n'
                    '0.0 — Полный комплект согласно нормативам, регулярное пополнение\n'
                    '0.5 — ЗИП есть, но не по всем позициям или недостаточно\n'
                    '1.0 — ЗИП отсутствует или исчерпан',
            'res2': 'Доступность компонентов для замены\n'
                    '0.0 — Все компоненты производятся, доступны для заказа\n'
                    '0.5 — Часть снята с производства, но есть аналоги или Б/У\n'
                    '1.0 — Оборудование снято с производства, найти замену крайне сложно'
        }


        self.entries = {}
        row = 0
        for label_text, key in entries:
            ttk.Label(data_frame, text=label_text).grid(row=row, column=0, sticky=tk.W, padx=5, pady=2)
            ent = ttk.Entry(data_frame, width=20)
            ent.grid(row=row, column=1, padx=5, pady=2)
            self.entries[key] = ent
            # Добавляем подсказки
            if key == 'year_commission':
                ToolTip(ent, "Год ввода в эксплуатацию (целое число)")
            elif key == 't_plan':
                ToolTip(ent, "Плановое время работы за год (часы)")
            elif key == 't_available':
                ToolTip(ent, "Фактическое время доступности (часы, не больше планового)")
            elif key == 'n_failures':
                ToolTip(ent, "Количество отказов")
            elif key == 'n_deviation':
                ToolTip(ent, "Количество отклонений параметров")
            elif key == 'p_anomaly_percent':
                ToolTip(ent, "Доля аномальных измерений (в %)")
            elif key == 'k_success':
                ToolTip(ent, "Количество успешных команд")
            elif key == 'k_total':
                ToolTip(ent, "Общее количество команд")
            row += 1

        ttk.Label(data_frame, text='Балльные оценки (0 — отлично, 1 — худшее состояние):',
                  font=Font(weight='bold')).grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1

        for label_text, key in ball_entries:
            ttk.Label(data_frame, text=label_text).grid(row=row, column=0, sticky=tk.W, padx=5, pady=2)
            ent = ttk.Entry(data_frame, width=20)
            ent.grid(row=row, column=1, padx=5, pady=2)
            self.entries[key] = ent
            ToolTip(ent, ball_tooltips.get(key, '0 — отлично, 1 — худшее состояние'))
            row += 1

        # Результаты на этой же вкладке (кратко)
        result_frame = ttk.LabelFrame(frame, text='Результаты расчёта', padding='5')
        result_frame.pack(fill=tk.X, pady=5)

        res_labels = ['Q1 (устойчивость)', 'Q2 (надёжность)', 'Q3 (измерения)',
                      'Q4 (задания)', 'Q5 (ПО)', 'Q6 (кибер)', 'Q7 (ресурс)', 'Q_total']
        self.result_vars = {}
        for i, label in enumerate(res_labels):
            ttk.Label(result_frame, text=label + ':').grid(row=i//4, column=(i%4)*2, sticky=tk.W, padx=5)
            var = tk.StringVar(value='')
            self.result_vars[label] = var
            ttk.Label(result_frame, textvariable=var, relief=tk.SUNKEN, width=12).grid(
                row=i//4, column=(i%4)*2+1, padx=5, pady=2)

        # Добавляем индикатор состояния
        ttk.Label(result_frame, text='Состояние:').grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.status_label = ttk.Label(result_frame, text='', font=Font(weight='bold'), width=15)
        self.status_label.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        # Кружок (используем текстовый символ ● с цветом)
        self.status_dot = ttk.Label(result_frame, text='●', font=('Arial', 16))
        self.status_dot.grid(row=2, column=2, padx=5)

        # Комментарий
        ttk.Label(frame, text='Комментарий:').pack(anchor=tk.W, pady=2)
        self.comment_entry = ttk.Entry(frame, width=80)
        self.comment_entry.pack(fill=tk.X, pady=2)
        ToolTip(self.comment_entry, "Дополнительные примечания")

        # Кнопки
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=5)

        self.calc_btn = ttk.Button(btn_frame, text='Рассчитать', command=self.calculate)
        self.calc_btn.pack(side=tk.LEFT, padx=5)
        ToolTip(self.calc_btn, "Выполнить расчёт показателей")

        self.save_btn = ttk.Button(btn_frame, text='Сохранить в БД', command=self.save_data, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT, padx=5)
        ToolTip(self.save_btn, "Сохранить результаты в базу данных")

        ttk.Button(btn_frame, text='Очистить поля', command=self.clear_fields).pack(side=tk.LEFT, padx=5)
        ToolTip(btn_frame.winfo_children()[-1], "Сбросить все поля ввода")

        ttk.Button(btn_frame, text='Загрузить CSV', command=self.import_csv).pack(side=tk.LEFT, padx=5)
        ToolTip(btn_frame.winfo_children()[-1], "Импортировать структуру объектов из CSV-файла")

        ttk.Button(btn_frame, text='Экспорт расчёта в CSV', command=self.export_current_calculation).pack(side=tk.LEFT, padx=5)
        ToolTip(btn_frame.winfo_children()[-1], "Сохранить текущий расчёт в CSV")

        ttk.Button(btn_frame, text='Выход', command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ToolTip(btn_frame.winfo_children()[-1], "Закрыть программу")

    def setup_tab_details(self):
        """Текстовое поле с прокруткой для детального отчёта."""
        frame = self.tab_details
        self.details_text = tk.Text(frame, wrap=tk.WORD, width=80, height=30)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.details_text.yview)
        self.details_text.configure(yscrollcommand=scrollbar.set)
        self.details_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def setup_tab_charts(self):
        """Подготовка места для графиков matplotlib."""
        frame = self.tab_charts
        if not MATPLOTLIB_AVAILABLE:
            ttk.Label(frame, text="Библиотека matplotlib не установлена. Графики недоступны.",
                      foreground="red").pack(expand=True)
            return

        # Создаём фигуру с двумя подграфиками
        self.fig = Figure(figsize=(8, 6), dpi=100)
        self.ax1 = self.fig.add_subplot(121)  # столбчатая диаграмма Q1..Q7
        self.ax2 = self.fig.add_subplot(122)  # круговая диаграмма весов
        self.canvas = FigureCanvasTkAgg(self.fig, master=frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        # Первоначально пустые графики
        self.update_charts(None)

    def setup_tab_history(self):
        frame = self.tab_history
        # Кнопка обновить
        btn_refresh = ttk.Button(frame, text='Обновить историю', command=self.refresh_history)
        btn_refresh.pack(pady=5)

        # Таблица
        columns = ('date', 'q1', 'q2', 'q3', 'q4', 'q5', 'q6', 'q7', 'q_total', 'comment')
        self.tree_history = ttk.Treeview(frame, columns=columns, show='headings', height=15)
        self.tree_history.heading('date', text='Дата')
        self.tree_history.heading('q1', text='Q1')
        self.tree_history.heading('q2', text='Q2')
        self.tree_history.heading('q3', text='Q3')
        self.tree_history.heading('q4', text='Q4')
        self.tree_history.heading('q5', text='Q5')
        self.tree_history.heading('q6', text='Q6')
        self.tree_history.heading('q7', text='Q7')
        self.tree_history.heading('q_total', text='Q_total')
        self.tree_history.heading('comment', text='Комментарий')

        # Настройка ширины колонок
        self.tree_history.column('date', width=140)
        self.tree_history.column('q1', width=60)
        self.tree_history.column('q2', width=60)
        self.tree_history.column('q3', width=60)
        self.tree_history.column('q4', width=60)
        self.tree_history.column('q5', width=60)
        self.tree_history.column('q6', width=60)
        self.tree_history.column('q7', width=60)
        self.tree_history.column('q_total', width=80)
        self.tree_history.column('comment', width=200)

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree_history.yview)
        self.tree_history.configure(yscrollcommand=scrollbar.set)
        self.tree_history.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Кнопка экспорта
        btn_export = ttk.Button(frame, text='Экспорт в CSV', command=self.export_history_csv)
        btn_export.pack(pady=5)

    def update_charts(self, results):
        """Обновляет графики на основе results (словарь с q1..q7)."""
        if not MATPLOTLIB_AVAILABLE:
            return
        self.ax1.clear()
        self.ax2.clear()
        if results is None:
            self.ax1.text(0.5, 0.5, 'Нет данных', ha='center', va='center')
            self.ax2.text(0.5, 0.5, 'Нет данных', ha='center', va='center')
        else:
            # Столбчатая диаграмма
            labels = ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7']
            values = [results['q1'], results['q2'], results['q3'],
                      results['q4'], results['q5'], results['q6'], results['q7']]
            colors = ['green' if v >= NORMATIVES['green_threshold'] else
                      ('red' if v < NORMATIVES['red_threshold'] else 'orange') for v in values]
            self.ax1.bar(labels, values, color=colors)
            self.ax1.set_ylim(0, 1)
            self.ax1.set_ylabel('Значение')
            self.ax1.set_title('Показатели Q1–Q7')
            for i, v in enumerate(values):
                self.ax1.text(i, v+0.02, f'{v:.2f}', ha='center', va='bottom')

            # Круговая диаграмма вклада с весами
            weights = [NORMATIVES['weight_Q1'], NORMATIVES['weight_Q2'],
                       NORMATIVES['weight_Q3'], NORMATIVES['weight_Q4'],
                       NORMATIVES['weight_Q5'], NORMATIVES['weight_Q6'],
                       NORMATIVES['weight_Q7']]
            # Для наглядности умножим каждый Q на его вес (вклад в итог)
            contribution = [values[i] * weights[i] for i in range(7)]
            self.ax2.pie(contribution, labels=labels, autopct='%1.1f%%', startangle=90)
            self.ax2.set_title('Вклад показателей в Q_total')

        self.fig.tight_layout()
        self.canvas.draw()

    # ----- Методы загрузки данных из БД -----
    def load_transgas(self):
        tg_list = db.get_transgas_list()
        self.transgas_dict = {name: id for id, name in tg_list}
        self.combo_transgas['values'] = list(self.transgas_dict.keys())
        if self.combo_transgas['values']:
            self.combo_transgas.current(0)
            self.on_transgas_selected()

    def on_transgas_selected(self, event=None):
        tg_name = self.combo_transgas.get()
        if not tg_name:
            return
        self.current_transgas_id = self.transgas_dict[tg_name]
        lpu_list = db.get_lpu_list(self.current_transgas_id)
        self.lpu_dict = {name: id for id, name in lpu_list}
        self.combo_lpu['values'] = list(self.lpu_dict.keys())
        if self.combo_lpu['values']:
            self.combo_lpu.current(0)
            self.on_lpu_selected()
        else:
            self.combo_lpu.set('')
            self.combo_kc.set('')
            self.current_lpu_id = None
            self.current_kc_id = None

    def on_lpu_selected(self, event=None):
        lpu_name = self.combo_lpu.get()
        if not lpu_name:
            return
        self.current_lpu_id = self.lpu_dict[lpu_name]
        kc_list = db.get_kc_list(self.current_lpu_id)
        self.kc_dict = {name: id for id, name in kc_list}
        self.combo_kc['values'] = list(self.kc_dict.keys())
        if self.combo_kc['values']:
            self.combo_kc.current(0)
            self.on_kc_selected()
        else:
            self.combo_kc.set('')
            self.current_kc_id = None

    def on_kc_selected(self, event=None):
        kc_name = self.combo_kc.get()
        if not kc_name:
            self.current_kc_id = None
            return
        self.current_kc_id = self.kc_dict[kc_name]
        # Загрузить последнюю оценку (если есть)
        last = db.get_last_assessment(self.current_kc_id)
        if last:
            # last: (year, t_plan, t_available, n_failures, n_deviation, p_anomaly_percent,
            #        k_success, k_total, po1, po2, po3, kib1, kib2, kib3, res1, res2, comment)
            fields = ['year_commission','t_plan','t_available','n_failures','n_deviation',
                      'p_anomaly_percent','k_success','k_total',
                      'po1','po2','po3','kib1','kib2','kib3','res1','res2']
            for i, key in enumerate(fields):
                self.entries[key].delete(0, tk.END)
                self.entries[key].insert(0, str(last[i]))
            self.comment_entry.delete(0, tk.END)
            self.comment_entry.insert(0, last[-1] if last[-1] else '')
            # Если хочешь сразу рассчитать – вызови self.calculate()
            # Но лучше дать пользователю самому нажать "Рассчитать"
        else:
            # Если нет истории – очистить поля (или оставить как есть)
            pass
        self.refresh_history()  # обновить историю при смене КЦ

    # ----- Валидация ввода -----
    def get_input_values(self):
        data = {}
        for key, entry in self.entries.items():
            val = entry.get().strip()
            if val == '':
                return None
            try:
                if key in ['year_commission', 'n_failures', 'n_deviation', 'k_success', 'k_total']:
                    data[key] = int(val)
                else:
                    data[key] = float(val)
            except ValueError:
                return None
        if data['t_available'] > data['t_plan']:
            messagebox.showerror('Ошибка', 'Доступное время не может быть больше планового')
            return None
        if data['k_success'] > data['k_total']:
            messagebox.showerror('Ошибка', 'Успешных команд не может быть больше общего количества')
            return None
        for key in ['po1','po2','po3','kib1','kib2','kib3','res1','res2']:
            if not (0.0 <= data[key] <= 1.0):
                messagebox.showerror('Ошибка', f'Значение {key} должно быть от 0 до 1')
                return None
        return data

    # ----- Расчёт и обновление интерфейса -----
    def calculate(self):
        if self.current_kc_id is None:
            messagebox.showwarning('Предупреждение', 'Выберите КЦ')
            return

        data = self.get_input_values()
        if data is None:
            messagebox.showerror('Ошибка', 'Заполните все поля корректными числами')
            return

        results = compute_indicators(data)

        # Отображаем краткие результаты на вкладке ввода
        self.result_vars['Q1 (устойчивость)'].set(str(results['q1']))
        self.result_vars['Q2 (надёжность)'].set(str(results['q2']))
        self.result_vars['Q3 (измерения)'].set(str(results['q3']))
        self.result_vars['Q4 (задания)'].set(str(results['q4']))
        self.result_vars['Q5 (ПО)'].set(str(results['q5']))
        self.result_vars['Q6 (кибер)'].set(str(results['q6']))
        self.result_vars['Q7 (ресурс)'].set(str(results['q7']))
        self.result_vars['Q_total'].set(str(results['q_total']))

        # Интерпретация Q_total
        q = results['q_total']
        if q >= NORMATIVES['green_threshold']:
            status = 'Хорошее'
            color = 'green'
        elif q >= NORMATIVES['red_threshold']:
            status = 'Удовлетворительное'
            color = 'orange'
        else:
            status = 'Критическое'
            color = 'red'
        self.status_label.config(text=status, foreground=color)
        self.status_dot.config(foreground=color)

        # Генерируем детальный отчёт и показываем на вкладке деталей
        report = generate_detailed_report(data, results)
        self.details_text.delete(1.0, tk.END)
        self.details_text.insert(1.0, report)

        # Обновляем графики
        self.update_charts(results)

        # Переключаемся на вкладку деталей (по желанию)
        self.notebook.select(self.tab_details)

        self.last_results = results
        self.last_input_data = data
        self.save_btn.config(state=tk.NORMAL)

    def save_data(self):
        if self.last_results is None:
            messagebox.showinfo('Инфо', 'Сначала выполните расчёт')
            return
        comment = self.comment_entry.get().strip()
        db.save_assessment(
            kc_id=self.current_kc_id,
            data=self.last_input_data,
            results=self.last_results,
            comment=comment
        )
        messagebox.showinfo('Успех', 'Оценка сохранена в базе данных')
        self.save_btn.config(state=tk.DISABLED)
        self.refresh_history()  # обновить историю после сохранения

    def clear_fields(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        for var in self.result_vars.values():
            var.set('')
        self.comment_entry.delete(0, tk.END)
        self.details_text.delete(1.0, tk.END)
        self.update_charts(None)
        self.save_btn.config(state=tk.DISABLED)
        self.last_results = None
        self.last_input_data = None
        self.status_label.config(text='')
        self.status_dot.config(foreground='black')

    def import_csv(self):
        filename = filedialog.askopenfilename(
            title='Выберите CSV-файл с иерархией',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')]
        )
        if not filename:
            return

        has_header = messagebox.askyesno('Заголовок', 'Первая строка файла содержит названия колонок?')
        try:
            added, errors = db.import_structure_from_csv(filename, has_header)
            msg = f'Добавлено КЦ: {added}'
            if errors:
                msg += f'\nОшибки ({len(errors)}):\n' + '\n'.join(errors[:5])
                if len(errors) > 5:
                    msg += f'\n... и ещё {len(errors)-5} ошибок'
            messagebox.showinfo('Результат импорта', msg)

            # Обновляем список трансгазов
            self.load_transgas()
        except Exception as e:
            messagebox.showerror('Ошибка', f'Не удалось импортировать: {e}')

    # ----- История и экспорт -----
    def refresh_history(self):
        if self.current_kc_id is None:
            return
        # Очищаем таблицу
        for row in self.tree_history.get_children():
            self.tree_history.delete(row)
        # Загружаем данные
        rows = db.get_assessment_history(self.current_kc_id)
        for row in rows:
            # row: (date, q1, q2, q3, q4, q5, q6, q7, q_total, comment)
            self.tree_history.insert('', tk.END, values=row)

    def export_history_csv(self):
        if self.current_kc_id is None:
            messagebox.showwarning('Предупреждение', 'Нет выбранного КЦ')
            return
        rows = db.get_assessment_history(self.current_kc_id)
        if not rows:
            messagebox.showinfo('Инфо', 'Нет данных для экспорта')
            return
        filename = filedialog.asksaveasfilename(
            defaultextension='.csv',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')]
        )
        if not filename:
            return
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['Дата', 'Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q_total', 'Комментарий'])
            writer.writerows(rows)
        messagebox.showinfo('Успех', f'Данные экспортированы в {filename}')

    def export_current_calculation(self):
        if self.last_results is None:
            messagebox.showwarning('Предупреждение', 'Сначала выполните расчёт')
            return
        filename = filedialog.asksaveasfilename(
            defaultextension='.csv',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')]
        )
        if not filename:
            return
        data = self.last_input_data
        results = self.last_results
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['Параметр', 'Значение'])
            for key, value in data.items():
                writer.writerow([RUS_NAMES.get(key, key), value])
            writer.writerow([])
            writer.writerow(['Показатель', 'Значение'])
            writer.writerow(['Q1 (устойчивость)', results['q1']])
            writer.writerow(['Q2 (надёжность)', results['q2']])
            writer.writerow(['Q3 (измерения)', results['q3']])
            writer.writerow(['Q4 (задания)', results['q4']])
            writer.writerow(['Q5 (ПО)', results['q5']])
            writer.writerow(['Q6 (кибер)', results['q6']])
            writer.writerow(['Q7 (ресурс)', results['q7']])
            writer.writerow(['Q_total', results['q_total']])
            writer.writerow([])
            writer.writerow(['Комментарий', self.comment_entry.get()])
        messagebox.showinfo('Успех', f'Расчёт экспортирован в {filename}')