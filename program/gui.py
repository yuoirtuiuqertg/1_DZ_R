from analysis.analysis_func import *
import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Импортируем твои классы из папки clas
from clas.target import Target
from clas.contur import LinearizedPNLoop

class GuidanceSystemApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Инженерный стенд: Контур пропорционального наведения")
        self.root.geometry("1100x800")


        self.config = {
            't_x': 5000.0, 't_y': 2000.0, 't_v': 200.0, 't_psi': 170.0,
            'm_v': 600.0, 'm_psi': 45.0
        }
        # --- ЛЕВАЯ ПАНЕЛЬ (Оперативное управление) ---
        left_panel = ttk.Frame(root, width=300, padding=10)
        left_panel.pack(side=tk.LEFT, fill=tk.Y)

        ttk.Label(left_panel, text="Панель управления", font=("Arial", 14, "bold")).pack(pady=(0, 15))

        # Кнопки управления
        ttk.Button(left_panel, text="⚙ Настройки Цели и ОУ", command=self.open_settings_window).pack(fill=tk.X, pady=5,
                                                                                                     ipady=5)
        ttk.Button(left_panel, text="📊 Аналитический Отчет", command=self.open_report_window).pack(fill=tk.X, pady=5,
                                                                                                   ipady=5)

        # Блок: Контур ПН
        lf_pn = ttk.LabelFrame(left_panel, text="Контур Управления")
        lf_pn.pack(fill=tk.X, pady=15, ipadx=5, ipady=5)

        ttk.Label(lf_pn, text="Навигационная постоянная (N):").pack(anchor=tk.W, pady=(5, 0))
        self.var_n = tk.DoubleVar(value=3.0)
        ttk.Scale(lf_pn, from_=1.0, to=6.0, variable=self.var_n).pack(fill=tk.X)
        self.lbl_n = ttk.Label(lf_pn, text="3.0")
        self.lbl_n.pack()

        ttk.Label(lf_pn, text="Инерция автопилота (T_ap, сек):").pack(anchor=tk.W, pady=(10, 0))
        self.var_tap = tk.DoubleVar(value=0.3)
        ttk.Scale(lf_pn, from_=0.0, to=1.5, variable=self.var_tap).pack(fill=tk.X)
        self.lbl_tap = ttk.Label(lf_pn, text="0.3")
        self.lbl_tap.pack()

        self.var_n.trace_add('write', lambda *args: self.lbl_n.config(text=f"{self.var_n.get():.1f}"))
        self.var_tap.trace_add('write', lambda *args: self.lbl_tap.config(text=f"{self.var_tap.get():.2f}"))

        # Блок: Маневр
        lf_man = ttk.LabelFrame(left_panel, text="Программа полета цели")
        lf_man.pack(fill=tk.X, pady=15, ipadx=5, ipady=5)
        self.var_man = tk.StringVar(value="snake")
        ttk.Radiobutton(lf_man, text="Прямолинейно", variable=self.var_man, value="none").pack(anchor=tk.W)
        ttk.Radiobutton(lf_man, text="Вираж (4g)", variable=self.var_man, value="turn").pack(anchor=tk.W)
        ttk.Radiobutton(lf_man, text="Змейка (3g, 0.2Hz)", variable=self.var_man, value="snake").pack(anchor=tk.W)
        ttk.Radiobutton(lf_man, text="Бросок (5g)", variable=self.var_man, value="jolt").pack(anchor=tk.W)

        # Запуск и логи
        ttk.Button(left_panel, text="▶ ЗАПУСК СИМУЛЯЦИИ", command=self.run_sim).pack(fill=tk.X, pady=20, ipady=10)
        self.lbl_res = ttk.Label(left_panel, text="Ждем запуска...", font=("Arial", 12, "bold"), foreground="gray")
        self.lbl_res.pack()

        # --- ПРАВАЯ ПАНЕЛЬ (Графики) ---
        right_panel = ttk.Frame(root)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(8, 8))
        self.fig.tight_layout(pad=4.0)
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_panel)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # ==========================================
    # ВСПЛЫВАЮЩЕЕ ОКНО НАСТРОЕК
    # ==========================================
    def open_settings_window(self):
        settings_win = tk.Toplevel(self.root)
        settings_win.title("Настройки начальных условий")
        settings_win.geometry("450x600")
        settings_win.grab_set()
        settings_win.resizable(False, False)

        entries = {}

        def add_input(parent, label, key):
            f = ttk.Frame(parent)
            f.pack(fill=tk.X, pady=5)
            ttk.Label(f, text=label, width=20).pack(side=tk.LEFT)
            e = ttk.Entry(f, width=10)
            e.insert(0, str(self.config[key]))
            e.pack(side=tk.RIGHT)
            entries[key] = e

        lf_t = ttk.LabelFrame(settings_win, text="Параметры Цели", padding=20)
        lf_t.pack(fill=tk.X, padx=10, pady=10)
        add_input(lf_t, "Нач. X (м):", 't_x')
        add_input(lf_t, "Нач. Y (м):", 't_y')
        add_input(lf_t, "Скорость (м/с):", 't_v')
        add_input(lf_t, "Курс (градусы):", 't_psi')

        lf_m = ttk.LabelFrame(settings_win, text="Параметры Ракеты (ОУ)", padding=20)
        lf_m.pack(fill=tk.X, padx=10, pady=10)
        add_input(lf_m, "Скорость (м/с):", 'm_v')
        add_input(lf_m, "Курс (градусы):", 'm_psi')

        def save_settings():
            try:
                for key in self.config.keys():
                    self.config[key] = float(entries[key].get())
                settings_win.destroy()
                self.lbl_res.config(text="Настройки обновлены.\nНажмите Запуск.", foreground="blue")
            except ValueError:
                messagebox.showerror("Ошибка", "Все поля должны быть числами!", parent=settings_win)

        ttk.Button(settings_win, text="Сохранить", command=save_settings).pack(pady=15, ipadx=20)

    # ==========================================
    # ВСПЛЫВАЮЩЕЕ ОКНО ОТЧЕТА (Символьная математика SymPy)
    # ==========================================
    def open_report_window(self):
        report_win = tk.Toplevel(self.root)
        report_win.title("Аналитический отчет ТАУ (Результаты)")
        report_win.geometry("1100x950")
        report_win.grab_set()

        # 1. Читаем параметры из интерфейса
        c = self.config
        n0_val = self.var_n.get()
        tap_val = self.var_tap.get()

        # Считаем текущую дальность и скорость сближения
        t_psi_rad, m_psi_rad = np.radians(c['t_psi']), np.radians(c['m_psi'])
        Rx, Ry = c['t_x'], c['t_y']
        R_val = np.hypot(Rx, Ry)
        dVx = c['t_v'] * np.cos(t_psi_rad) - c['m_v'] * np.cos(m_psi_rad)
        dVy = c['t_v'] * np.sin(t_psi_rad) - c['m_v'] * np.sin(m_psi_rad)
        Vsbl_val = -(Rx * dVx + Ry * dVy) / R_val

        # ========================================================
        # 2. РАБОТА СИМВОЛЬНОГО ДВИЖКА (Фоновые расчеты)
        # ========================================================
        # ВАЖНО: Вернули omega и S_0 для расчета флюктуаций
        p, R_sym, V_sym, N0_sym, omega, S_0 = sp.symbols('p R V_sbl N0 omega S_0', real=True)

        # Передаточные функции
        W_razm = (N0_sym * V_sym) / (R_sym * p - 2 * V_sym)
        W_kz = 1 / (R_sym * p - 2 * V_sym)
        Phi_h = sp.simplify(W_kz / (1 + W_razm))

        # А. Устойчивость (получаем только итоговую цифру)
        poles = evaluate_stability(W_razm, p)
        pole_value = float(poles[0].subs({N0_sym: n0_val, R_sym: R_val, V_sym: Vsbl_val}))
        stability_str = "УСТОЙЧИВА" if pole_value < 0 else "НЕУСТОЙЧИВА"

        # Б. Коэффициенты ошибок (только цифры)
        coeffs_sym = get_dynamic_error_coeffs(Phi_h, p, max_order=2)
        try:
            c0_val = float(coeffs_sym['c_0'].subs({N0_sym: n0_val, R_sym: R_val, V_sym: Vsbl_val}))
            c1_val = float(coeffs_sym['c_1'].subs({N0_sym: n0_val, R_sym: R_val, V_sym: Vsbl_val}))
            c2_val = float(coeffs_sym['c_2'].subs({N0_sym: n0_val, R_sym: R_val, V_sym: Vsbl_val}))

            err_str = (f"c0 (позиционная)   = {c0_val:.6e} с^2/м\n"
                       f"c1 (скоростная)    = {c1_val:.6e} с^3/м\n"
                       f"c2 (ускорительная) = {c2_val:.6e} с^4/м")
        except ZeroDivisionError:
            err_str = "Ошибка расчета: N <= 2 (Деление на ноль)."

        # ========================================================
        # В. ПУНКТ 4: Флюктуации от шума ИВС (Численный расчет)
        # ========================================================
        S0_val = 0.1  # Задаем константу: спектральная плотность шума радара (м^2/Гц)

        # Передаточная функция от шума радара к промаху
        Phi_noise = sp.simplify(W_razm / (1 + W_razm))

        # Вызываем твою функцию (она формирует объект интеграла)
        integral_noise = evaluate_fluctuation_noise(Phi_noise, S_0, p, omega)

        # Подставляем в интеграл все текущие цифры
        integral_with_numbers = integral_noise.subs({
            S_0: S0_val,
            N0_sym: n0_val,
            R_sym: R_val,
            V_sym: Vsbl_val
        })

        # Просим SymPy вычислить определенный интеграл от -oo до +oo
        try:
            # .doit() запускает математическое интегрирование
            D_noise_val = float(integral_with_numbers.doit())
            noise_str = f"Дисперсия промаха (D_ш) = {D_noise_val:.4f} м^2"
        except Exception:
            # Если SymPy не сможет взять интеграл аналитически (бывает при сложных ПФ)
            noise_str = "Ошибка численного интегрирования спектра."
        # ========================================================
        # 3. ФОРМИРОВАНИЕ ТЕКСТА ОТЧЕТА
        # ========================================================
        report_text = f"""АВТОМАТИЧЕСКИЙ ОТЧЕТ ИССЛЕДОВАНИЯ КОНТУРА ПН

1. ТЕКУЩИЕ ПАРАМЕТРЫ СИСТЕМЫ:
--------------------------------------------------
Дальность (R)              = {R_val:.1f} м
Скорость сближения (Vсбл)  = {Vsbl_val:.1f} м/с
Навигационная постоянная (N)= {n0_val:.1f}

2. ОЦЕНКА УСТОЙЧИВОСТИ:
--------------------------------------------------
Численное значение полюса  = {pole_value:.4f}
Вердикт                    : {stability_str}

3. КОЭФФИЦИЕНТЫ ДИНАМИЧЕСКИХ ОШИБОК:
--------------------------------------------------
{err_str}

4. ОЦЕНКА ВЛИЯНИЯ ШУМОВ ИВС (Радара):
--------------------------------------------------
Спектральная плотность (S0) = {S0_val} м^2/Гц
{noise_str}
"""
        txt_box = tk.Text(report_win, font=("Consolas", 12), wrap=tk.WORD, bg="#f4f4f4", padx=20, pady=20)
        txt_box.insert(tk.END, report_text)
        txt_box.config(state=tk.DISABLED)
        txt_box.pack(fill=tk.BOTH, expand=True)

        ttk.Button(report_win, text="Закрыть", command=report_win.destroy).pack(pady=10, ipadx=20)

    # ==========================================
    # ЛОГИКА СИМУЛЯЦИИ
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

        hist = {'xm': [], 'ym': [], 'xt': [], 'yt': [], 't': [], 'jym': [], 'jyt': []}
        dt, time = 0.01, 0.0
        R = 99999

        for _ in range(4000):
            target.step(dt)
            R, Vsbl = missile.step(target.get_observable_state(), dt)

            hist['xm'].append(missile.x);
            hist['ym'].append(missile.y)
            hist['xt'].append(target.x);
            hist['yt'].append(target.y)
            hist['jym'].append(missile.j_y / 9.81);
            hist['jyt'].append(target.j_y / 9.81)
            hist['t'].append(time)

            time += dt
            if R < 5.0 or Vsbl < 0:
                break

        self.ax1.clear();
        self.ax2.clear()

        self.ax1.plot(hist['xm'], hist['ym'], 'b-', label='Ракета')
        self.ax1.plot(hist['xt'], hist['yt'], 'r--', label='Цель')
        self.ax1.plot(hist['xm'][0], hist['ym'][0], 'bo')
        self.ax1.plot(hist['xt'][0], hist['yt'][0], 'ro')
        self.ax1.set_title("Кинематика в пространстве");
        self.ax1.set_aspect('equal')
        self.ax1.grid(True);
        self.ax1.legend()

        self.ax2.plot(hist['t'], hist['jyt'], 'r--', label='Цель')
        self.ax2.plot(hist['t'], hist['jym'], 'g-', label='Ракета')
        self.ax2.set_title("Перегрузки (g)");
        self.ax2.grid(True);
        self.ax2.legend()

        status = "✅ Попадание!" if R < 5.0 else "❌ ПРОМАХ!"
        color = "green" if R < 5.0 else "red"
        self.lbl_res.config(text=f"{status}\nВремя: {time:.2f} с\nПромах: {R:.1f} м", foreground=color)

        self.canvas.draw()


if __name__ == "__main__":
    root = tk.Tk()
    app = GuidanceSystemApp(root)
    root.mainloop()