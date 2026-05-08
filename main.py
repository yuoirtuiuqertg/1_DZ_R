import customtkinter as ctk

from program.gui import GuidanceSystemApp


# Импортируем наш класс из файла gui.py
# (Если gui.py лежит с main.py в одной папке)



# Если вы оставили gui.py в папке program, то импорт будет таким:
# from program.gui import GuidanceSystemApp

def main():
    # Создаем главное окно приложения
    app_root = ctk.CTk()

    # Инициализируем наш интерфейс, передавая ему окно
    app = GuidanceSystemApp(app_root)

    # Запускаем бесконечный цикл обработки событий окна
    app_root.mainloop()


if __name__ == "__main__":
    main()