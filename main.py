import numpy as np
import matplotlib.pyplot as plt

from clas.contur import LinearizedPNLoop
from clas.target import Target


# Импорт твоих классов



def main():
    print("Запуск полной пространственной модели...")
    dt = 0.01

    # Создаем Цель (вылетает из x=5000, y=2000)
    target = Target(x0=5000.0, y0=2000.0, v0=300.0, psi0=np.radians(170.0))
    target.set_maneuver_straight()

    # Создаем ОУ (стартует из 0,0)
    pn_loop = LinearizedPNLoop(x0=0.0, y0=0.0, v0=500.0, psi0=np.radians(45.0), N0=1.0, T_ap=1.5)

    # Словари для графиков
    hist = {'x_m': [], 'y_m': [], 'x_t': [], 'y_t': [], 't': [], 'jy_m': [], 'jy_t': []}
    time = 0.0

    # Главный цикл симуляции
    for _ in range(4000):
        # 1. Цель летит
        target.step(dt)

        # 2. ОУ снимает показания радара
        visible_data = target.get_observable_state()

        # 3. ОУ наводится и летит
        R, V_sbl = pn_loop.step(visible_data, dt)

        # Сохранение данных
        hist['x_m'].append(pn_loop.x);
        hist['y_m'].append(pn_loop.y)
        hist['x_t'].append(target.x);
        hist['y_t'].append(target.y)
        hist['jy_m'].append(pn_loop.j_y / 9.81);
        hist['jy_t'].append(target.j_y / 9.81)
        hist['t'].append(time)

        time += dt

        # Проверка окончания полета
        if R < 5.0:
            print(f"Прямое попадание! Время: {time:.2f} с. Промах: {R:.2f} м.")
            break
        if V_sbl < 0:
            print(f"Ракета пролетела мимо! Время: {time:.2f} с. Промах: {R:.2f} м.")
            break

    # =======================================================
    # ОТРИСОВКА (КАРТА БОЯ + ПЕРЕГРУЗКИ)
    # =======================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 9))
    fig.tight_layout(pad=4.0)

    # График 1: Реальная карта (X, Y)
    ax1.plot(hist['x_m'], hist['y_m'], 'b-', label='ОУ (Ракета)')
    ax1.plot(hist['x_t'], hist['y_t'], 'r--', label='Цель')
    ax1.plot(hist['x_m'][0], hist['y_m'][0], 'bo', label='Старт ОУ')
    ax1.plot(hist['x_t'][0], hist['y_t'][0], 'ro', label='Старт Цели')
    ax1.set_title("Траектории сближения в пространстве (X, Y)")
    ax1.set_xlabel("X (метры)")
    ax1.set_ylabel("Y (метры)")
    ax1.set_aspect('equal', 'box')  # Важно для пропорций
    ax1.grid(True);
    ax1.legend()

    # График 2: Перегрузки
    ax2.plot(hist['t'], hist['jy_t'], 'r--', label='Цель (Возмущение)')
    ax2.plot(hist['t'], hist['jy_m'], 'g-', label='Ракета (Реакция)')
    ax2.set_title("Поперечные перегрузки n_y (g)")
    ax2.set_xlabel("Время, с")
    ax2.set_ylabel("Перегрузка, g")
    ax2.grid(True);
    ax2.legend()

    plt.show()


if __name__ == "__main__":
    main()