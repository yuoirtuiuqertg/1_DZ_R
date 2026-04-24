import numpy as np


class Target:
    """
    Класс маневрирующей цели в 2D пространстве (Абсолютные координаты).
    Полностью изолированная сущность: живет по своим внутренним часам
    и транслирует наружу только свои координаты и вектор скорости.
    """

    def __init__(self, x0, y0, v0, psi0):
        # 1. Фазовые координаты в пространстве
        self.x = x0  # Текущая координата X (м)
        self.y = y0  # Текущая координата Y (м)
        self.v = v0  # Модуль скорости (м/с)
        self.psi = psi0  # Угол пути / курс (рад)

        # 2. Внутренние переменные динамики
        self.j_y = 0.0  # Фактическое поперечное ускорение в данный момент (м/с^2)
        self.time = 0.0  # Внутреннее время цели (сек)

        # 3. Настройки программы полета
        self.maneuver = 'none'  # Тип текущего маневра
        self.params = {}  # Словарь с параметрами маневра (время старта, амплитуда и т.д.)

    # ========================================================
    # БЛОК 1: ПРОФИЛИ МАНЕВРИРОВАНИЯ (Программы полета)
    # ========================================================

    def set_maneuver_straight(self):
        """1. Прямолинейный полет (0g). Тест на идеальную кинематику."""
        self.maneuver = 'none'
        self.params = {}

    def set_maneuver_turn(self, start_time, g_load):
        """
        2. Простой вираж. Тест на статическую ошибку контура.
        Цель закладывает вираж с постоянной перегрузкой.
        """
        self.maneuver = 'turn'
        self.params = {
            't_start': start_time,
            'j_max': g_load * 9.81
        }

    def set_maneuver_snake(self, start_time, g_load, freq_hz):
        """
        3. Змейка (Гармонический). Тест на фазовое запаздывание (резонанс).
        Цель совершает колебательные движения в горизонтальной плоскости.
        """
        self.maneuver = 'snake'
        self.params = {
            't_start': start_time,
            'amp': g_load * 9.81,  # Амплитуда ускорения
            'omega': 2.0 * np.pi * freq_hz  # Круговая частота (рад/с)
        }

    def set_maneuver_jolt(self, start_time, duration, g_load):
        """
        4. Бросок. Тест переходного процесса (времени реакции).
        Резкий, кратковременный скачок перегрузки (противоракетный рывок).
        """
        self.maneuver = 'jolt'
        self.params = {
            't_start': start_time,
            't_end': start_time + duration,
            'j_max': g_load * 9.81
        }

    # ========================================================
    # БЛОК 2: ВНУТРЕННЯЯ ФИЗИКА (Скрыто от ракеты)
    # ========================================================

    def _calculate_acceleration(self):
        """Генерирует текущее поперечное ускорение (j_y) строго по плану."""
        if self.maneuver == 'none':
            return 0.0

        t = self.time
        p = self.params

        if self.maneuver == 'turn':
            if t >= p['t_start']:
                return p['j_max']

        elif self.maneuver == 'snake':
            if t >= p['t_start']:
                return p['amp'] * np.sin(p['omega'] * (t - p['t_start']))

        elif self.maneuver == 'jolt':
            if p['t_start'] <= t <= p['t_end']:
                return p['j_max']

        return 0.0

    def step(self, dt):
        """
        Метод интегрирования кинематики на 1 шаг (dt).
        Вызывается главным циклом (часами вселенной).
        """
        self.time += dt

        # 1. Узнаем требуемое ускорение по плану
        self.j_y = self._calculate_acceleration()

        # 2. Искривление траектории (изменение угла пути)
        psi_dot = self.j_y / self.v
        self.psi += psi_dot * dt

        # 3. Перемещение в пространстве
        self.x += self.v * np.cos(self.psi) * dt
        self.y += self.v * np.sin(self.psi) * dt

    # ========================================================
    # БЛОК 3: ИНТЕРФЕЙС ДЛЯ РАДАРА (ГСН)
    # ========================================================

    def get_observable_state(self):
        """
        Возвращает параметры, которые физически может измерить
        радиолокатор ракеты (Координаты и проекции скоростей).
        Внимание: ракета НЕ получает доступ к self.j_y или self.maneuver!
        """
        vx = self.v * np.cos(self.psi)
        vy = self.v * np.sin(self.psi)

        return self.x, self.y, vx, vy