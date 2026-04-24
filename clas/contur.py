import numpy as np


class LinearizedPNLoop:
    """
    Класс Объекта Управления (Ракеты) с контуром пропорционального наведения.
    Внимание: математика внутри теперь нелинейная (пространственная).
    """

    def __init__(self, x0, y0, v0, psi0, N0, T_ap):
        self.x = x0
        self.y = y0
        self.v = v0
        self.psi = psi0  # Курс ракеты

        self.N0 = N0  # Навигационная постоянная
        self.T_ap = T_ap  # Инерция автопилота

        self.j_y = 0.0  # Реализуемое поперечное ускорение

    def step(self, target_state, dt):
        """
        Один такт работы контура управления.
        target_state - кортеж (x, y, vx, vy), полученный от ГСН.
        """
        # Распаковка данных с радара
        tx, ty, tvx, tvy = target_state

        # ========================================================
        # БЛОК 1: ИЗМЕРИТЕЛЬ (Виртуальная ГСН)
        # ========================================================
        Rx = tx - self.x
        Ry = ty - self.y
        R = np.hypot(Rx, Ry)

        mx = self.v * np.cos(self.psi)
        my = self.v * np.sin(self.psi)

        dVx = tvx - mx
        dVy = tvy - my

        V_sbl = -(Rx * dVx + Ry * dVy) / R
        eps_dot = (Rx * dVy - Ry * dVx) / (R ** 2)

        # ========================================================
        # БЛОК 2: ВЫЧИСЛИТЕЛЬ (Бортовой компьютер)
        # ========================================================
        jy_req = self.N0 * V_sbl * eps_dot
        max_g = 15.0 * 9.81
        jy_req = np.clip(jy_req, -max_g, max_g)

        # ========================================================
        # БЛОК 3: ОБЪЕКТ УПРАВЛЕНИЯ (Автопилот и Планер)
        # ========================================================
        if self.T_ap > 0:
            self.j_y += ((jy_req - self.j_y) / self.T_ap) * dt
        else:
            self.j_y = jy_req

            # Исполнение маневра
        self.psi += (self.j_y / self.v) * dt
        self.x += self.v * np.cos(self.psi) * dt
        self.y += self.v * np.sin(self.psi) * dt

        return R, V_sbl