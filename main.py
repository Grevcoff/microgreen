import customtkinter as ctk
from tkinter import messagebox
import sys
from database import Database
from ui.main_window import MainWindow
from utils.backup import BackupManager
from utils.notifications_scheduler import NotificationsScheduler


class MicroGreenApp:
    """Главный класс приложения"""
    
    def __init__(self):
        # Настройка темы с акцентным зеленым цветом
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Инициализация базы данных
        self.db = Database()
        
        # Авто-смена статусов при запуске
        self.db.auto_update_statuses()
        
        # Инициализация менеджера бэкапов
        self.backup_manager = BackupManager()
        self.backup_manager.schedule_daily_backup("23:59")
        
        # Создание главного окна
        self.root = ctk.CTk()
        self.root.title("MicroGreen Tracker")
        self.root.geometry("1252x800")
        
        # Главное окно
        self.main_window = MainWindow(self.root, self.db, self.backup_manager)

        # Планировщик Telegram‑дайджестов
        self.notifications = NotificationsScheduler(self.root, self.db)
        self.notifications.start()
        
        # Запускаем проверку бэкапов через after() (без threading)
        self.schedule_backup_check()
    
    def schedule_backup_check(self):
        """Планирует проверку бэкапов через after()"""
        self.backup_manager.check_and_run()
        # Проверяем каждую минуту (60000 мс)
        self.root.after(60000, self.schedule_backup_check)
    
    def run(self):
        """Запускает приложение"""
        self.root.mainloop()


if __name__ == "__main__":
    app = MicroGreenApp()
    app.run()
