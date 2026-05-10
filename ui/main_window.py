import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime, timedelta
from database import Database
from utils.backup import BackupManager
from models import Lot
from ui.create_lot_dialog import CreateLotDialog
from ui.lot_card_dialog import LotCardDialog
from ui.varieties_window import VarietiesWindow
from ui.buyers_window import BuyersWindow
from ui.reports_window import ReportsWindow
from ui.orders_window import OrdersWindow
from ui.notifications_telegram_window import NotificationsTelegramWindow


class MainWindow(ctk.CTkFrame):
    """Главное окно приложения - Dashboard"""
    
    def __init__(self, master, db: Database, backup_manager: BackupManager):
        super().__init__(master)
        self.db = db
        self.backup_manager = backup_manager
        
        self.pack(fill="both", expand=True)
        
        self.create_sidebar()
        self.create_content_area()
        self.show_dashboard()
    
    def create_sidebar(self):
        """Создает боковую панель навигации"""
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        
        # Заголовок
        title_label = ctk.CTkLabel(
            self.sidebar, 
            text="MicroGreen\nTracker", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=30)
        
        # Кнопки навигации
        nav_items = [
            ("📊", "Главная", self.show_dashboard),
            ("🌱", "Шаблоны культур", self.show_varieties),
            ("👥", "Покупатели", self.show_buyers),
            ("📦", "Заказы / накладные", self.show_orders),
            ("📈", "Отчеты", self.show_reports),
            ("📣", "Telegram", self.show_notifications_telegram),
            ("💾", "Бэкапы", self.show_backups),
            ("⚙️", "Настройки", self.show_settings),
        ]
        
        for icon, text, command in nav_items:
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"{icon}  {text}",
                font=ctk.CTkFont(size=13),
                height=50,
                anchor="w",
                command=command
            )
            btn.pack(pady=5, padx=20, fill="x")
        
        # Переключатель темы
        self.theme_switch = ctk.CTkSwitch(
            self.sidebar,
            text="Тёмная тема",
            command=self.toggle_theme
        )
        self.theme_switch.select()
        self.theme_switch.pack(pady=30, padx=20)
    
    def create_content_area(self):
        """Создает область контента"""
        self.content_frame = ctk.CTkFrame(self)
        self.content_frame.pack(side="right", fill="both", expand=True)
    
    def clear_content(self):
        """Очищает область контента"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
    
    def show_dashboard(self):
        """Показывает дашборд"""
        self.clear_content()
        
        # Верхняя панель - 4 карточки статистики
        self.stats_frame = ctk.CTkFrame(self.content_frame)
        self.stats_frame.pack(pady=20, padx=20, fill="x")
        
        self.update_stats()
        
        # Центральная панель - таблица лотков
        self.create_lots_panel()
        
        # Нижняя панель - кнопки действий
        self.create_bottom_panel()
    
    def update_stats(self):
        """Обновляет статистику на дашборде"""
        # Очищаем старые карточки
        for widget in self.stats_frame.winfo_children():
            widget.destroy()
        
        stats = self.db.get_dashboard_stats()
        
        # Карточка 1: Прибыль за месяц
        profit_color = "#2CC985" if stats['monthly_profit'] > 0 else "#F44336"
        self.create_stat_card(self.stats_frame, "💰 Прибыль за месяц", 
                            f"{stats['monthly_profit']:.2f} ₽", profit_color)
        
        # Карточка 2: Готово к продаже
        self.create_stat_card(self.stats_frame, "📦 Готово к продаже", 
                            str(stats['ready_count']), "#2196F3")
        
        # Карточка 3: В работе
        self.create_stat_card(self.stats_frame, "⏳ В работе", 
                            str(stats['in_progress_count']), "#FF9800")
        
        # Карточка 4: % списаний
        writeoff_color = "#F44336" if stats['writeoff_percent'] > 10 else "white"
        self.create_stat_card(self.stats_frame, "❌ % списаний", 
                            f"{stats['writeoff_percent']:.1f}%", writeoff_color)
    
    def create_stat_card(self, parent, title, value, color="white"):
        """Создает карточку статистики"""
        frame = ctk.CTkFrame(parent)
        frame.pack(side="left", expand=True, fill="both", padx=10, pady=10)
        
        icon = title.split()[0]
        icon_label = ctk.CTkLabel(frame, text=icon, font=ctk.CTkFont(size=30))
        icon_label.pack(pady=10)
        
        value_label = ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=32, weight="bold"), 
                                   text_color=color)
        value_label.pack()
        
        title_text = title.split(" ", 1)[1] if " " in title else title
        title_label = ctk.CTkLabel(frame, text=title_text, font=ctk.CTkFont(size=14))
        title_label.pack(pady=5)
    
    def create_lots_panel(self):
        """Создает панель с таблицей лотков"""
        lots_frame = ctk.CTkFrame(self.content_frame)
        lots_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # Фильтры
        filter_frame = ctk.CTkFrame(lots_frame)
        filter_frame.pack(fill="x", pady=10)
        
        # Фильтр по культуре
        ctk.CTkLabel(filter_frame, text="Культура:").pack(side="left", padx=5)
        varieties = self.db.get_all_varieties()
        variety_names = ["Все"] + [v['name'] for v in varieties]
        self.variety_filter = ctk.CTkComboBox(filter_frame, values=variety_names, width=150)
        self.variety_filter.set("Все")
        self.variety_filter.pack(side="left", padx=5)
        
        # Фильтр по статусу
        ctk.CTkLabel(filter_frame, text="Статус:").pack(side="left", padx=5)
        status_names = ["Все", "В темноте", "Вытягивается", "Продажа"]
        self.status_filter = ctk.CTkComboBox(filter_frame, values=status_names, width=150)
        self.status_filter.set("Все")
        self.status_filter.pack(side="left", padx=5)
        
        # Кнопка применения фильтров
        apply_btn = ctk.CTkButton(filter_frame, text="Применить", command=self.apply_filters)
        apply_btn.pack(side="left", padx=5)
        
        # Таблица лотков
        self.lots_table_frame = ctk.CTkScrollableFrame(lots_frame)
        self.lots_table_frame.pack(fill="both", expand=True, pady=10)
        
        self.load_lots_table()
    
    def load_lots_table(self, variety_filter=None, status_filter=None):
        """Загружает таблицу лотков"""
        # Очищаем таблицу
        for widget in self.lots_table_frame.winfo_children():
            widget.destroy()
        
        # Заголовок таблицы
        headers = ["Код", "Культура", "Посев", "Статус", "Дней", "Осталось", "Себестоимость", "Цена", "Прибыль"]
        column_widths = [100, 150, 100, 100, 50, 60, 100, 100, 100]  # Фиксированные ширины столбцов
        header_frame = ctk.CTkFrame(self.lots_table_frame)
        header_frame.pack(fill="x")
        
        for header, width in zip(headers, column_widths):
            label = ctk.CTkLabel(header_frame, text=header, font=ctk.CTkFont(size=12, weight="bold"), width=width, anchor="w")
            label.pack(side="left", padx=2, pady=5)
        
        # Получаем данные с фильтрами
        variety_id = None
        if variety_filter and variety_filter != "Все":
            variety = next((v for v in self.db.get_all_varieties() if v['name'] == variety_filter), None)
            if variety:
                variety_id = variety['id']
        
        status = None
        if status_filter and status_filter != "Все":
            dashboard_labels = {"В темноте": "dark", "Вытягивается": "growing", "Продажа": "ready"}
            status_map = {v: k for k, v in Lot.STATUS_LABELS.items()}
            status = dashboard_labels.get(status_filter) or status_map.get(status_filter)
        
        lots = self.db.get_lots_filtered(variety_id=variety_id, status=status)
        
        # Строки таблицы
        for lot in lots:
            self.create_lot_row(lot)
    
    def create_lot_row(self, lot):
        """Создает строку лотка"""
        # Визуальное выделение для готовых лотков (после истечения дней роста)
        variety = self.db.get_variety_by_id(lot['variety_id'])
        is_ready = False
        if variety:
            sow_date = datetime.strptime(lot['sow_datetime'], "%Y-%m-%d %H:%M:%S")
            days_passed = (datetime.now() - sow_date).days
            is_ready = days_passed >= variety['growing_days']
        
        row_fg_color = "#E8F5E9" if is_ready else "transparent"  # Светло-зеленый фон для готовых, прозрачный для остальных
        row_frame = ctk.CTkFrame(self.lots_table_frame, fg_color=row_fg_color)
        row_frame.pack(fill="x", pady=2)
        
        # Расчет дней
        sow_date = datetime.strptime(lot['sow_datetime'], "%Y-%m-%d %H:%M:%S")
        days_passed = (datetime.now() - sow_date).days
        
        # Расчет оставшихся дней
        days_left = None
        if variety:
            total_days = variety['growing_days']
            days_left = total_days - days_passed
        
        # Цвет статуса согласно спецификации
        status_colors = {
            'seeded': '#FFC107',  # желтый
            'dark': '#8B4513',    # коричневый
            'light': '#2196F3',   # синий
            'growing': '#4CAF50', # зеленый
            'ready': '#FF9800',   # оранжевый
            'harvested': '#8BC34A', # светло-зеленый
            'sold': '#FFD700',    # золотой
            'written_off': '#F44336' # красный
        }
        status_color = status_colors.get(lot['status'], '#9E9E9E')
        status_label = Lot.STATUS_LABELS.get(lot['status'], lot['status'])
        
        # Данные
        values = [
            lot['lot_code'],
            lot.get('variety_name', ''),
            lot['sow_datetime'][:10],
            status_label,
            str(days_passed),
            str(days_left) if days_left is not None else '-',
            f"{lot['total_cost']:.2f} ₽" if lot['total_cost'] else '-',
            f"{lot['sale_price']:.2f} ₽" if lot['sale_price'] else '-',
            f"{lot['profit']:.2f} ₽" if lot['profit'] else '-'
        ]
        
        # Значения
        column_widths = [100, 150, 100, 100, 50, 60, 100, 100, 100]
        for i, (value, width) in enumerate(zip(values, column_widths)):
            fg_color = status_color if i == 3 else "white"
            label = ctk.CTkLabel(row_frame, text=value, font=ctk.CTkFont(size=12), 
                               text_color=fg_color, width=width, anchor="w")
            label.pack(side="left", padx=2, pady=3)
        
        # Кнопки действий
        actions_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        actions_frame.pack(side="right", padx=5)
        
        # Сменить статус (только вперед)
        if lot['status'] in ['dark', 'growing']:
            advance_btn = ctk.CTkButton(actions_frame, text="➡️", width=30, height=25,
                                       command=lambda l=lot: self.advance_status(l),
                                       fg_color="#2196F3")
            advance_btn.pack(side="left", padx=1)
        
        # Продать
        if lot['status'] == 'ready':
            sell_btn = ctk.CTkButton(actions_frame, text="💰", width=30, height=25,
                                    command=lambda l=lot: self.sell_lot(l),
                                    fg_color="#2CC985")
            sell_btn.pack(side="left", padx=1)
        
        # Списать
        if lot['status'] not in ['sold', 'written_off']:
            writeoff_btn = ctk.CTkButton(actions_frame, text="❌", width=30, height=25,
                                        command=lambda l=lot: self.writeoff_lot(l),
                                        fg_color="#F44336")
            writeoff_btn.pack(side="left", padx=1)
        
        # Редактировать
        edit_btn = ctk.CTkButton(actions_frame, text="✏️", width=30, height=25,
                               command=lambda l=lot: self.open_lot_card(l))
        edit_btn.pack(side="left", padx=1)
    
    def apply_filters(self):
        """Применяет фильтры"""
        variety = self.variety_filter.get()
        status = self.status_filter.get()
        self.load_lots_table(variety, status)
    
    def create_bottom_panel(self):
        """Создает нижнюю панель с кнопками"""
        bottom_frame = ctk.CTkFrame(self.content_frame)
        bottom_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkButton(bottom_frame, text="+ Новый лоток", command=self.create_new_lot,
                      height=40, width=150, font=ctk.CTkFont(size=13), fg_color="#2CC985").pack(side="left", padx=5)
        ctk.CTkButton(bottom_frame, text="📦 Массовая продажа", command=self.bulk_sell,
                      height=40, width=150, font=ctk.CTkFont(size=13), fg_color="#2196F3").pack(side="left", padx=5)
        ctk.CTkButton(bottom_frame, text="📈 Отчеты", command=self.show_reports,
                      height=40, width=150, font=ctk.CTkFont(size=13)).pack(side="left", padx=5)
        ctk.CTkButton(bottom_frame, text="⚙️ Настройки", command=self.show_settings,
                      height=40, width=150, font=ctk.CTkFont(size=13)).pack(side="left", padx=5)
        ctk.CTkButton(bottom_frame, text="📦 Шаблоны культур", command=self.show_varieties,
                      height=40, width=150, font=ctk.CTkFont(size=13)).pack(side="left", padx=5)
    
    def create_new_lot(self):
        """Открывает диалог создания нового лотка"""
        if hasattr(self, '_create_lot_dialog') and self._create_lot_dialog.winfo_exists():
            self._create_lot_dialog.lift()
            return
        dialog = CreateLotDialog(self, self.db, self.refresh_dashboard)
        self._create_lot_dialog = dialog
    
    def refresh_dashboard(self):
        """Обновляет дашборд и статистику"""
        self.load_lots_table()
        self.update_stats()
    
    def bulk_sell(self):
        """Открывает диалог массовой продажи"""
        from ui.bulk_sell_dialog import BulkSellDialog
        dialog = BulkSellDialog(self, self.db, self.refresh_dashboard)
    
    def open_lot_card(self, lot):
        """Открывает карточку лотка"""
        if hasattr(self, '_lot_card_dialog') and self._lot_card_dialog.winfo_exists():
            self._lot_card_dialog.lift()
            return
        dialog = LotCardDialog(self, self.db, lot, self.refresh_dashboard)
        self._lot_card_dialog = dialog
    
    def harvest_lot(self, lot):
        """Собирает лоток"""
        self.db.update_lot_status(lot['id'], 'harvested', datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.load_lots_table()
        messagebox.showinfo("Успешно", f"Лоток {lot['lot_code']} собран")
    
    def sell_lot(self, lot):
        """Продает лоток"""
        dialog = LotCardDialog(self, self.db, lot, self.refresh_dashboard)
    
    def writeoff_lot(self, lot):
        """Списывает лоток"""
        from ui.writeoff_dialog import WriteoffDialog
        dialog = WriteoffDialog(self, self.db, lot, self.refresh_dashboard)
    
    def advance_status(self, lot):
        """Переводит статус на следующий этап"""
        success, message = self.db.advance_lot_status(lot['id'])
        if success:
            self.load_lots_table()
            self.update_stats()
        else:
            messagebox.showinfo("Информация", message)
    
    def show_varieties(self):
        """Показывает окно управления сортами"""
        self.clear_content()
        self.varieties_window = VarietiesWindow(self.content_frame, self.db)
    
    def show_buyers(self):
        """Показывает окно управления покупателями"""
        self.clear_content()
        self.buyers_window = BuyersWindow(self.content_frame, self.db)

    def show_orders(self):
        """Заказы, подбор партий и накладные"""
        self.clear_content()
        self.orders_window = OrdersWindow(self.content_frame, self.db)

    def show_notifications_telegram(self):
        """Настройки Telegram и предпросмотр дайджеста"""
        self.clear_content()
        self.notifications_window = NotificationsTelegramWindow(self.content_frame, self.db)
    
    def show_reports(self):
        """Показывает окно отчетов"""
        self.clear_content()
        self.reports_window = ReportsWindow(self.content_frame, self.db)
    
    def show_backups(self):
        """Показывает окно управления бэкапами"""
        self.clear_content()
        
        title = ctk.CTkLabel(
            self.content_frame,
            text="Управление бэкапами",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=20)
        
        # Кнопка создания бэкапа
        backup_btn = ctk.CTkButton(
            self.content_frame,
            text="Создать бэкап сейчас",
            command=self.create_manual_backup,
            height=50
        )
        backup_btn.pack(pady=20)
        
        # Список бэкапов
        backups_frame = ctk.CTkFrame(self.content_frame)
        backups_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        backups = self.backup_manager.get_available_backups()
        
        if backups:
            for backup in backups:
                backup_info = ctk.CTkLabel(
                    backups_frame,
                    text=f"{backup['filename']} - {backup['created'].strftime('%Y-%m-%d %H:%M')} - {backup['size']} байт",
                    font=ctk.CTkFont(size=14)
                )
                backup_info.pack(pady=5, padx=20, anchor="w")
        else:
            no_backup = ctk.CTkLabel(
                backups_frame,
                text="Бэкапов пока нет",
                font=ctk.CTkFont(size=16)
            )
            no_backup.pack(pady=20)
    
    def create_manual_backup(self):
        """Создает бэкап вручную"""
        try:
            backup_path = self.backup_manager.create_backup()
            messagebox.showinfo("Успешно", f"Бэкап создан:\n{backup_path}")
            self.show_backups()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось создать бэкап:\n{str(e)}")
    
    def show_settings(self):
        """Показывает окно настроек"""
        self.clear_content()
        
        title = ctk.CTkLabel(
            self.content_frame,
            text="Настройки",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=20)
        
        settings_frame = ctk.CTkFrame(self.content_frame)
        settings_frame.pack(pady=20, padx=20, fill="x")
        
        info_label = ctk.CTkLabel(
            settings_frame,
            text="MicroGreen Tracker v2.0\n\n"
                 "Локальное приложение для учета микрозелени\n"
                 "База данных: SQLite\n"
                 "Технологии: Python, CustomTkinter",
            font=ctk.CTkFont(size=16)
        )
        info_label.pack(pady=20)
    
    def toggle_theme(self):
        """Переключает тему"""
        current = ctk.get_appearance_mode()
        if current == "dark":
            ctk.set_appearance_mode("light")
            self.theme_switch.deselect()
        else:
            ctk.set_appearance_mode("dark")
            self.theme_switch.select()
        
        # Обновляем все виджеты
        self.update_idletasks()
