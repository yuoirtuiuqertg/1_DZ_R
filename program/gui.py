import sys
import os
import numpy as np
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Импортируем ваши классы
from clas.target import Target
from clas.contur import LinearizedPNLoop
from analysis.analysis_func import *

# --- НАСТРОЙКИ СТИЛЯ CUSTOMTKINTER ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class GuidanceSystemApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Инженерный стенд: Контур пропорционального наведения")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)

        self.config = {
            't_x': 5000.0, 't_y': 2000.0, 't_v': 200.0, 't_psi': 170.0,
            'm_v': 600.0, 'm_psi': 45.0
        }

        # --- СТИЛИЗАЦИЯ MATPLOTLIB ПОД ТЕМНУЮ ТЕМУ ---
        plt.style.use('dark_background')
        self.plot_bg_color = '#2B2B2B'
        self.plot_grid_color = '#444444'

        # Настраиваем сетку главного окна
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # ==========================================
        # --- ЛЕВАЯ ПАНЕЛЬ (УПРАВЛЕНИЕ) ---
        # ==========================================
        left_panel = ctk.CTkFrame(self.root, width=320, corner_radius=0)
        left_panel.grid(row=0, column=0, sticky="nsew")
        left_panel.grid_propagate(False)

        controls_frame = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        controls_frame.pack(fill="both", expand=True, padx=15, pady=15)

        ctk.CTkLabel(controls_frame, text="Панель управления", font=ctk.CTkFont(size=20, weight="bold")).pack(
            anchor="w", pady=(0, 20))

        ctk.CTkButton(controls_frame, text="⚙ Настройки Объекта и ОУ", command=self.open_settings_window,
                      fg_color="transparent", border_width=1, text_color="#DCE4EE").pack(fill="x", pady=(0, 20),
                                                                                         ipady=5)

        # Контур Управления
        lf_pn = ctk.CTkFrame(controls_frame, corner_radius=8)
        lf_pn.pack(fill="x", pady=(0, 20), ipadx=10, ipady=10)

        ctk.CTkLabel(lf_pn, text="Контур Управления", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w",
                                                                                                     padx=10,
                                                                                                     pady=(10, 5))

        self.var_n = tk.DoubleVar(value=3.0)
        lbl_n_frame = ctk.CTkFrame(lf_pn, fg_color="transparent")
        lbl_n_frame.pack(fill="x", padx=10)
        ctk.CTkLabel(lbl_n_frame, text="Навигационная постоянная (N):").pack(side="left")
        self.lbl_n = ctk.CTkLabel(lbl_n_frame, text="3.0", font=ctk.CTkFont(weight="bold"), text_color="#3B8ED0")
        self.lbl_n.pack(side="right")
        ctk.CTkSlider(lf_pn, from_=1.0, to=6.0, variable=self.var_n, number_of_steps=50).pack(fill="x", padx=10,
                                                                                              pady=(0, 15))

        self.var_tap = tk.DoubleVar(value=0.3)
        lbl_tap_frame = ctk.CTkFrame(lf_pn, fg_color="transparent")
        lbl_tap_frame.pack(fill="x", padx=10)
        ctk.CTkLabel(lbl_tap_frame, text="Инерция автопилота (T_ap, с):").pack(side="left")
        self.lbl_tap = ctk.CTkLabel(lbl_tap_frame, text="0.3", font=ctk.CTkFont(weight="bold"), text_color="#3B8ED0")
        self.lbl_tap.pack(side="right")
        ctk.CTkSlider(lf_pn, from_=0.0, to=1.5, variable=self.var_tap, number_of_steps=150).pack(fill="x", padx=10,
                                                                                                 pady=(0, 10))

        self.var_n.trace_add('write', lambda *args: self.lbl_n.configure(text=f"{self.var_n.get():.1f}"))
        self.var_tap.trace_add('write', lambda *args: self.lbl_tap.configure(text=f"{self.var_tap.get():.2f}"))

        # Программа полета Объекта
        lf_man = ctk.CTkFrame(controls_frame, corner_radius=8)
        lf_man.pack(fill="x", pady=(0, 20), ipadx=10, ipady=10)
        ctk.CTkLabel(lf_man, text="Программа полета Объекта", font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w",
                                                                                                          padx=10,
                                                                                                          pady=(10, 10))

        self.var_man = tk.StringVar(value="snake")
        rb_args = {"variable": self.var_man, "radiobutton_width": 18, "radiobutton_height": 18}
        ctk.CTkRadioButton(lf_man, text="Прямолинейно", value="none", **rb_args).pack(anchor="w", padx=10, pady=6)
        ctk.CTkRadioButton(lf_man, text="Вираж (4g)", value="turn", **rb_args).pack(anchor="w", padx=10, pady=6)
        ctk.CTkRadioButton(lf_man, text="Змейка (3g, 0.2Hz)", value="snake", **rb_args).pack(anchor="w", padx=10,
                                                                                             pady=6)
        ctk.CTkRadioButton(lf_man, text="Бросок (5g)", value="jolt", **rb_args).pack(anchor="w", padx=10, pady=(6, 10))

        # Запуск и статус
        ctk.CTkButton(controls_frame, text="▶ ЗАПУСК СИМУЛЯЦИИ", command=self.run_sim,
                      height=45, font=ctk.CTkFont(weight="bold", size=14)).pack(fill="x", pady=(15, 5))

        self.lbl_res = ctk.CTkLabel(controls_frame, text="Ждем запуска...", text_color="gray",
                                    font=ctk.CTkFont(size=13, weight="bold"))
        self.lbl_res.pack(pady=10)

        # ==========================================
        # --- ПРАВАЯ ПАНЕЛЬ (ГРАФИКИ И СХЕМА) ---
        # ==========================================
        right_panel = ctk.CTkFrame(self.root, corner_radius=0, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)

        top_bar = ctk.CTkFrame(right_panel, fg_color="transparent")
        top_bar.pack(side="top", fill="x", pady=(0, 10))

        ctk.CTkLabel(top_bar, text="Анализ точек:", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left",
                                                                                                   padx=(0, 15))

        self.p1_enabled = False
        self.p2_enabled = False
        self.active_pen = None

        self.btn_p1 = ctk.CTkButton(top_bar, text="🟣 Фиолетовая точка", command=lambda: self.toggle_marker('purple'),
                                    fg_color="#333333", hover_color="#444444", text_color="white", corner_radius=6)
        self.btn_p1.pack(side="left", padx=5)

        self.btn_p2 = ctk.CTkButton(top_bar, text="🟠 Оранжевая точка", command=lambda: self.toggle_marker('orange'),
                                    fg_color="#333333", hover_color="#444444", text_color="white", corner_radius=6)
        self.btn_p2.pack(side="left", padx=5)

        # Схема (Canvas Tkinter интегрированный в CTk)
        scheme_frame = ctk.CTkFrame(right_panel, corner_radius=8, fg_color="#2B2B2B")
        scheme_frame.pack(side="top", fill="x", pady=(0, 10))
        self.init_scheme(scheme_frame)

        # Графики Matplotlib
        self.fig = plt.figure(figsize=(10, 6))
        self.fig.patch.set_facecolor(self.plot_bg_color)

        self.ax1 = plt.subplot2grid((2, 2), (0, 0), colspan=2, fig=self.fig)
        self.ax2 = plt.subplot2grid((2, 2), (1, 0), fig=self.fig)
        self.ax3 = plt.subplot2grid((2, 2), (1, 1), fig=self.fig)

        for ax in [self.ax1, self.ax2, self.ax3]:
            ax.set_facecolor(self.plot_bg_color)
            ax.tick_params(colors='#DCE4EE')
            ax.xaxis.label.set_color('#DCE4EE')
            ax.yaxis.label.set_color('#DCE4EE')
            ax.title.set_color('#DCE4EE')
            for spine in ax.spines.values():
                spine.set_edgecolor('#555555')

        self.fig.tight_layout(pad=3.0)

        self.canvas = FigureCanvasTkAgg(self.fig, master=right_panel)
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

        self.canvas.mpl_connect("button_press_event", self.on_click)
        self.hist_data = None

        self.p1_idx, self.p2_idx = None, None
        self.marker1, self.marker2 = None, None

    # ==========================================
    # СТРУКТУРНАЯ СХЕМА
    # ==========================================
    def init_scheme(self, parent):
        # Используем обычный Canvas, но красим под темную тему
        self.scheme_canvas = tk.Canvas(parent, bg="#2B2B2B", height=400, highlightthickness=0)
        self.scheme_canvas.pack(fill="x", expand=True, padx=10, pady=10)
        self.dyn_texts = {}
        self.current_w, self.current_h = 0, 0
        self.scheme_canvas.bind("<Configure>", self.on_scheme_resize)

    def on_scheme_resize(self, event):
        if event.width == self.current_w and event.height == self.current_h:
            return
        self.current_w = event.width
        self.current_h = event.height
        if event.width > 100 and event.height > 100:
            self.redraw_scheme(event.width, event.height)

    def redraw_scheme(self, w, h):
        c = self.scheme_canvas
        for widget in c.winfo_children():
            widget.destroy()
        c.delete("all")

        y_main, y_top, y_bot = h * 0.70, h * 0.40, h * 0.95
        x_start, x_sum, x_1r, x_1p, x_ou, x_end = w * 0.05, w * 0.12, w * 0.30, w * 0.50, w * 0.75, w * 0.95
        x_fb = x_1r

        line_color = "#E0E0E0"
        box_bg = "#333333"
        box_outline = "#777777"
        text_col = "#E0E0E0"

        self.scheme_title = c.create_text(20, 20, text="Структурная схема контура ПН (Ожидание клика)",
                                          anchor=tk.W, font=("Arial", 10, "bold"), fill="#A6A6A6")

        def make_info_btn(x, y, block_id):
            btn = tk.Button(c, text="?", font=("Arial", 7, "bold"), fg="white", bg="#555555",
                            relief=tk.FLAT, cursor="hand2", command=lambda b=block_id: self.show_block_info(b))
            c.create_window(x, y, window=btn, width=16, height=16)

        # 1. Вход в Сумматор
        c.create_line(x_start, y_main, x_sum - 15, y_main, arrow=tk.LAST, width=2, fill=line_color)
        c.create_text((x_start + x_sum) / 2, y_main - 15, text="J_ц", font=("Arial", 10, "italic"), fill=text_col)

        # 2. Сумматор
        c.create_oval(x_sum - 15, y_main - 15, x_sum + 15, y_main + 15, width=2, fill=box_bg, outline=line_color)
        c.create_line(x_sum - 15, y_main - 15, x_sum + 15, y_main + 15, width=2, fill=line_color)
        c.create_line(x_sum - 15, y_main + 15, x_sum + 15, y_main - 15, width=2, fill=line_color)

        # 3. От Сумматора к 1/R
        c.create_line(x_sum + 15, y_main, x_1r - 45, y_main, arrow=tk.LAST, width=2, fill=line_color)

        # 4. Блок 1/R
        c.create_rectangle(x_1r - 45, y_main - 30, x_1r + 45, y_main + 30, width=2, outline=box_outline, fill=box_bg)
        c.create_text(x_1r, y_main, text="1 / R", font=("Arial", 7, "bold"), fill=text_col)
        self.dyn_texts['R'] = c.create_text(x_1r, y_main + 50, text="R = --", font=("Consolas", 8), fill="#569CD6")
        make_info_btn(x_1r + 35, y_main - 40, '1_R')

        # 5. От 1/R к 1/p
        c.create_line(x_1r + 45, y_main, x_1p - 45, y_main, arrow=tk.LAST, width=2, fill=line_color)
        c.create_text((x_1r + x_1p) / 2, y_main - 15, text="ω_лв", font=("Arial", 10, "italic"), fill=text_col)

        # 6. Блок 1/p
        c.create_rectangle(x_1p - 45, y_main - 30, x_1p + 45, y_main + 30, width=2, outline=box_outline, fill=box_bg)
        c.create_text(x_1p, y_main, text="1 / p", font=("Arial",7, "bold"), fill=text_col)
        make_info_btn(x_1p + 35, y_main - 40, '1_p')

        # 7. От 1/p к ОУ
        c.create_line(x_1p + 45, y_main, x_ou - 85, y_main, arrow=tk.LAST, width=2, fill=line_color)
        c.create_text((x_1p + x_ou) / 2, y_main - 15, text="ε", font=("Arial", 10, "italic"), fill=text_col)

        # 8. Блок ОУ
        c.create_rectangle(x_ou - 85, y_main - 35, x_ou + 85, y_main + 35, width=2, outline=box_outline, fill=box_bg)
        c.create_text(x_ou, y_main, text="(ГСН, АП, Рак)", font=("Arial", 7), fill=text_col)
        self.dyn_texts['N0V'] = c.create_text(x_ou, y_main + 55, text="K = --", font=("Arial", 8), fill="#F44747")
        make_info_btn(x_ou + 75, y_main - 45, 'OU')

        # 9. От ОУ к выходу
        c.create_line(x_ou + 85, y_main, x_end, y_main, arrow=tk.LAST, width=2, fill=line_color)
        c.create_text(x_end - 20, y_main - 15, text="J_р", font=("Arial", 10, "italic"), fill=text_col)

        # --- ОБРАТНЫЕ СВЯЗИ ---
        x_takeoff_top = x_1p + 65
        c.create_line(x_takeoff_top, y_main, x_takeoff_top, y_top, width=2, fill=line_color)
        c.create_line(x_takeoff_top, y_top, x_fb + 60, y_top, arrow=tk.LAST, width=2, fill=line_color)

        # 10. Блок 2*Vсбл
        c.create_rectangle(x_fb - 60, y_top - 25, x_fb + 60, y_top + 25, width=2, outline=box_outline, fill=box_bg)
        c.create_text(x_fb, y_top, text="2 * Vсбл", font=("Arial", 7, "bold"), fill=text_col)
        self.dyn_texts['V'] = c.create_text(x_fb, y_top + 45, text="Vсбл = --", font=("Consolas", 8), fill="#569CD6")
        make_info_btn(x_fb + 50, y_top - 35, '2V')

        c.create_line(x_fb - 60, y_top, x_sum, y_top, width=2, fill=line_color)
        c.create_line(x_sum, y_top, x_sum, y_main - 15, arrow=tk.LAST, width=2, fill=line_color)

        x_takeoff_bot = x_ou + 105
        c.create_line(x_takeoff_bot, y_main, x_takeoff_bot, y_bot, width=2, fill=line_color)
        c.create_line(x_takeoff_bot, y_bot, x_sum, y_bot, width=2, fill=line_color)
        c.create_line(x_sum, y_bot, x_sum, y_main + 15, arrow=tk.LAST, width=2, fill=line_color)

        # 11. Рамка "Кинематическое звено"
        c.create_rectangle(x_sum - 35, y_top - 45, x_takeoff_top + 15, y_main + 75, outline="#888888", width=1,
                           dash=(5, 5))
        c.create_text(x_1r, y_top - 55, text="КИНЕМАТИЧЕСКОЕ ЗВЕНО", font=("Arial", 10, "bold"), fill="#888888")

        if self.active_pen == 'purple' and self.p1_idx is not None:
            self.update_scheme_data(self.p1_idx, "🟣 Точка 1", "#E0B0FF")
        elif self.active_pen == 'orange' and self.p2_idx is not None:
            self.update_scheme_data(self.p2_idx, "🟠 Точка 2", "#FFD580")

    def show_block_info(self, block_id):
        infos = {
            '1_R': "Блок «1/R»\n\nГеометрический трансформатор. Пересчитывает линейную скорость в угловую скорость вращения линии визирования.",
            '1_p': "Блок «1/p» (Интегратор)\n\nПревращает угловую скорость в текущий угол линии визирования (ε).",
            'OU': "Блок «ОУ» (Объект Управления)\n\nВключает ГСН, Автопилот и Ракету. Реализует закон ПН.",
            '2V': "Блок «2Vсбл»\n\nКинематическая обратная связь. Отражает влияние ускорения ракеты на скорость вращения ЛВ."
        }
        messagebox.showinfo("Справка", infos.get(block_id, ""))

    def update_scheme_data(self, idx, point_name, color):
        if not hasattr(self, 'scheme_canvas'): return

        R = self.hist_data['R'][idx]
        V = self.hist_data['Vsbl'][idx]
        N0 = self.var_n.get()
        gain = N0 * V

        self.scheme_canvas.itemconfig(self.dyn_texts['R'], text=f"R = {R:.1f} м")
        self.scheme_canvas.itemconfig(self.dyn_texts['V'], text=f"Vсбл = {V:.1f} м/с")
        self.scheme_canvas.itemconfig(self.dyn_texts['N0V'], text=f"K = {gain:.1f}")
        self.scheme_canvas.itemconfig(self.scheme_title, text=f"Параметры схемы для: {point_name}", fill=color)

    # ==========================================
    # ЛОГИКА УМНЫХ ПЕРЕКЛЮЧАТЕЛЕЙ
    # ==========================================
    def toggle_marker(self, color):
        if color == 'purple':
            if not self.p1_enabled:
                self.p1_enabled = True
                self.active_pen = 'purple'
            else:
                if self.active_pen != 'purple':
                    self.active_pen = 'purple'
                else:
                    self.p1_enabled = False
                    self.active_pen = 'orange' if self.p2_enabled else None
                    self.p1_idx = None
                    if self.marker1: self.marker1.set_data([], [])

        elif color == 'orange':
            if not self.p2_enabled:
                self.p2_enabled = True
                self.active_pen = 'orange'
            else:
                if self.active_pen != 'orange':
                    self.active_pen = 'orange'
                else:
                    self.p2_enabled = False
                    self.active_pen = 'purple' if self.p1_enabled else None
                    self.p2_idx = None
                    if self.marker2: self.marker2.set_data([], [])

        self.update_buttons_ui()
        self.update_bode_plots()

        if self.active_pen == 'purple' and self.p1_idx is not None:
            self.update_scheme_data(self.p1_idx, "🟣 Точка 1", "#E0B0FF")
        elif self.active_pen == 'orange' and self.p2_idx is not None:
            self.update_scheme_data(self.p2_idx, "🟠 Точка 2", "#FFD580")
        elif self.active_pen is None:
            self.scheme_canvas.itemconfig(self.scheme_title, text="Структурная схема контура ПН (Нет активных точек)",
                                          fill="#A6A6A6")

    def update_buttons_ui(self):
        # CTkButton не имеет relief, меняем fg_color
        if self.p1_enabled:
            text = "▶ 🟣 Фиолетовая [АКТИВНА]" if self.active_pen == 'purple' else "🟣 Фиолетовая (Горит)"
            self.btn_p1.configure(text=text, fg_color="#6A1B9A", hover_color="#8E24AA")
        else:
            self.btn_p1.configure(text="🟣 Фиолетовая точка", fg_color="#333333", hover_color="#444444")

        if self.p2_enabled:
            text = "▶ 🟠 Оранжевая [АКТИВНА]" if self.active_pen == 'orange' else "🟠 Оранжевая (Горит)"
            self.btn_p2.configure(text=text, fg_color="#E65100", hover_color="#EF6C00")
        else:
            self.btn_p2.configure(text="🟠 Оранжевая точка", fg_color="#333333", hover_color="#444444")

    def on_click(self, event):
        if self.hist_data is None or event.inaxes != self.ax1 or self.active_pen is None:
            return

        x, y = event.xdata, event.ydata
        xm = np.array(self.hist_data['xm'])
        ym = np.array(self.hist_data['ym'])
        idx = np.argmin((xm - x) ** 2 + (ym - y) ** 2)

        if self.active_pen == 'purple':
            self.p1_idx = idx
            if self.marker1: self.marker1.set_data([xm[idx]], [ym[idx]])
            self.update_scheme_data(idx, "🟣 Точка 1", "#E0B0FF")
        elif self.active_pen == 'orange':
            self.p2_idx = idx
            if self.marker2: self.marker2.set_data([xm[idx]], [ym[idx]])
            self.update_scheme_data(idx, "🟠 Точка 2", "#FFD580")

        self.update_bode_plots()

    # ==========================================
    # ГРАФИКИ БОДЕ
    # ==========================================
    def update_bode_plots(self):
        self.ax2.clear()
        self.ax3.clear()

        if self.p1_idx is None and self.p2_idx is None:
            self.ax2.set_title("АЧХ (Включите кнопку и кликните по траектории)", color="gray", fontsize=11)
            self.ax3.set_title("ФЧХ (Включите кнопку и кликните по траектории)", color="gray", fontsize=11)
            self.ax2.grid(True, which="both", ls="--", alpha=0.3, color=self.plot_grid_color)
            self.ax3.grid(True, which="both", ls="--", alpha=0.3, color=self.plot_grid_color)
            self.canvas.draw_idle()
            return

        self.ax2.set_title("Сравнение АЧХ", fontweight='bold', color='#DCE4EE')
        self.ax2.set_ylabel("АЧХ (дБ)")
        self.ax2.set_xlabel("Частота (рад/с)")
        self.ax2.grid(True, which="both", ls="--", alpha=0.5, color=self.plot_grid_color)

        self.ax3.set_title("Сравнение ФЧХ", fontweight='bold', color='#DCE4EE')
        self.ax3.set_ylabel("ФЧХ (град)")
        self.ax3.set_xlabel("Частота (рад/с)")
        self.ax3.grid(True, which="both", ls="--", alpha=0.5, color=self.plot_grid_color)

        w = np.logspace(-1, 2, 200)
        N0 = self.var_n.get()

        def draw_bode(idx, color, label):
            R = max(self.hist_data['R'][idx], 0.1)
            V = self.hist_data['Vsbl'][idx]
            t = self.hist_data['t'][idx]
            p = V * (2 - N0) / R
            status = "Уст." if p < 0 else "Неуст."

            mag = (N0 * abs(V)) / np.sqrt((R * w) ** 2 + (2 * V) ** 2)
            mag_db = 20 * np.log10(mag + 1e-9)
            phase = np.degrees(np.arctan2(-R * w, -2 * V))

            legend_text = f"{label}: R={R:.0f}м, p={p:.2f} [{status}]"

            self.ax2.semilogx(w, mag_db, color=color, linewidth=2, label=legend_text)
            self.ax3.semilogx(w, phase, color=color, linewidth=2, linestyle='-', label=f"{label} (t={t:.2f}с)")

        if self.p1_idx is not None: draw_bode(self.p1_idx, '#E0B0FF', 'Точка 1')
        if self.p2_idx is not None: draw_bode(self.p2_idx, '#FFD580', 'Точка 2')

        # Задаем цвета текста в легенде для темной темы
        leg2 = self.ax2.legend(loc='lower left', fontsize=9, facecolor='#333333', edgecolor='#555555')
        for text in leg2.get_texts(): text.set_color('#DCE4EE')

        leg3 = self.ax3.legend(loc='lower left', fontsize=9, facecolor='#333333', edgecolor='#555555')
        for text in leg3.get_texts(): text.set_color('#DCE4EE')

        self.canvas.draw_idle()

    # ==========================================
    # НАСТРОЙКИ
    # ==========================================
    def open_settings_window(self):
        settings_win = ctk.CTkToplevel(self.root)
        settings_win.title("Настройки начальных условий")
        settings_win.geometry("400x550")
        settings_win.grab_set()
        settings_win.resizable(False, False)

        entries = {}

        def add_input(parent, label, key):
            f = ctk.CTkFrame(parent, fg_color="transparent")
            f.pack(fill="x", pady=5)
            ctk.CTkLabel(f, text=label, width=150, anchor="w").pack(side="left")
            e = ctk.CTkEntry(f, width=100)
            e.insert(0, str(self.config[key]))
            e.pack(side="right")
            entries[key] = e

        lf_t = ctk.CTkFrame(settings_win, corner_radius=8)
        lf_t.pack(fill="x", padx=15, pady=15, ipadx=10, ipady=10)
        ctk.CTkLabel(lf_t, text="Параметры Объекта", font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(0, 10))
        add_input(lf_t, "Нач. X (м):", 't_x')
        add_input(lf_t, "Нач. Y (м):", 't_y')
        add_input(lf_t, "Скорость (м/с):", 't_v')
        add_input(lf_t, "Курс (градусы):", 't_psi')

        lf_m = ctk.CTkFrame(settings_win, corner_radius=8)
        lf_m.pack(fill="x", padx=15, pady=(0, 15), ipadx=10, ipady=10)
        ctk.CTkLabel(lf_m, text="Параметры Ракеты", font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(0, 10))
        add_input(lf_m, "Скорость (м/с):", 'm_v')
        add_input(lf_m, "Курс (градусы):", 'm_psi')

        def save_settings():
            try:
                for key in self.config.keys():
                    self.config[key] = float(entries[key].get())
                settings_win.destroy()
                self.lbl_res.configure(text="Настройки обновлены. Нажмите Запуск.", text_color="#3B8ED0")
            except ValueError:
                messagebox.showerror("Ошибка", "Все поля должны быть числами!", parent=settings_win)

        ctk.CTkButton(settings_win, text="Сохранить настройки", command=save_settings).pack(pady=10)

    # ==========================================
    # СИМУЛЯЦИЯ
    # ==========================================
    def run_sim(self):
        c = self.config
        n0 = self.var_n.get()
        tap = self.var_tap.get()

        target = Target(x0=c['t_x'], y0=c['t_y'], v0=c['t_v'], psi0=np.radians(c['t_psi']))

        m = self.var_man.get()
        if m == "none":
            target.set_maneuver_straight()
        elif m == "turn":
            target.set_maneuver_turn(start_time=1.0, g_load=4.0)
        elif m == "snake":
            target.set_maneuver_snake(start_time=1.0, g_load=3.0, freq_hz=0.2)
        elif m == "jolt":
            target.set_maneuver_jolt(start_time=3.0, duration=2.0, g_load=5.0)

        missile = LinearizedPNLoop(x0=0.0, y0=0.0, v0=c['m_v'], psi0=np.radians(c['m_psi']), N0=n0, T_ap=tap)

        hist = {'xm': [], 'ym': [], 'xt': [], 'yt': [], 't': [], 'jym': [], 'jyt': [], 'R': [], 'Vsbl': []}
        dt, time = 0.01, 0.0
        R = 99999

        max_sim_seconds = 40.0
        max_steps = int(max_sim_seconds / dt)

        for _ in range(max_steps):
            target.step(dt)
            R, Vsbl = missile.step(target.get_observable_state(), dt)

            hist['xm'].append(missile.x)
            hist['ym'].append(missile.y)
            hist['xt'].append(target.x)
            hist['yt'].append(target.y)
            hist['jym'].append(missile.j_y / 9.81)
            hist['jyt'].append(target.j_y / 9.81)
            hist['t'].append(time)
            hist['R'].append(R)
            hist['Vsbl'].append(Vsbl)

            time += dt
            if R < 5.0 or Vsbl < 0:
                break

        self.hist_data = hist

        self.p1_enabled, self.p2_enabled = False, False
        self.active_pen, self.p1_idx, self.p2_idx = None, None, None
        self.update_buttons_ui()

        self.scheme_canvas.itemconfig(self.dyn_texts['R'], text="R = -- м")
        self.scheme_canvas.itemconfig(self.dyn_texts['V'], text="Vсбл = -- м/с")
        self.scheme_canvas.itemconfig(self.dyn_texts['N0V'], text="K = --")
        self.scheme_canvas.itemconfig(self.scheme_title, text="Структурная схема контура ПН (Ожидание клика)",
                                      fill="#A6A6A6")

        self.ax1.clear()

        # Заменили цвета линий, чтобы они хорошо читались на черном
        self.ax1.plot(hist['xm'], hist['ym'], color='#569CD6', linestyle='-', label='ОУ')
        self.ax1.plot(hist['xt'], hist['yt'], color='#F44747', linestyle='--', label='Объект')
        self.ax1.plot(hist['xm'][0], hist['ym'][0], 'o', color='#569CD6')
        self.ax1.plot(hist['xt'][0], hist['yt'][0], 'o', color='#F44747')

        self.marker1, = self.ax1.plot([], [], 'o', color='#E0B0FF', markersize=10, fillstyle='none', markeredgewidth=2)
        self.marker2, = self.ax1.plot([], [], 'o', color='#FFD580', markersize=10, fillstyle='none', markeredgewidth=2)

        self.ax1.set_title("Кинематика в пространстве", color='#DCE4EE')
        self.ax1.set_xlabel("Координата X (м)")
        self.ax1.set_ylabel("Координата Y (м)")
        self.ax1.set_aspect('equal')
        self.ax1.grid(True, alpha=0.3, color=self.plot_grid_color)

        leg1 = self.ax1.legend(facecolor='#333333', edgecolor='#555555')
        for text in leg1.get_texts(): text.set_color('#DCE4EE')

        self.update_bode_plots()

        status = "✅ Попадание!" if R < 5.0 else "❌ ПРОМАХ!"
        c_status = "#4CAF50" if R < 5.0 else "#F44336"
        self.lbl_res.configure(text=f"{status}\nВремя: {time:.2f} с\nПромах: {R:.1f} м", text_color=c_status, font=("Consolas", 20))

        self.canvas.draw()


if __name__ == "__main__":
    app_root = ctk.CTk()
    app = GuidanceSystemApp(app_root)
    app_root.mainloop()