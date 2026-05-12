import customtkinter as ctk
from tkinter import messagebox
from database import Database


class VarietiesWindow(ctk.CTkFrame):
    """Окно управления сортами"""
    
    def __init__(self, master, db: Database):
        super().__init__(master)
        self.db = db
        
        self.pack(fill="both", expand=True)
        self.create_ui()
        self.load_varieties()
    
    def create_ui(self):
        """Создает интерфейс"""
        # Заголовок
        title = ctk.CTkLabel(
            self,
            text="Управление сортами",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=20)
        
        # Кнопка добавления
        add_btn = ctk.CTkButton(
            self,
            text="+ Добавить сорт",
            command=self.show_add_dialog,
            height=50,
            width=200
        )
        add_btn.pack(pady=10)
        
        # Таблица сортов
        self.table_frame = ctk.CTkFrame(self)
        self.table_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Заголовки таблицы
        headers = ["Название", "Семян/лоток (г)", "Цена/г (₽)", "Дней", "Баз (₽)", "Цена продажи (₽)", "Действия"]
        self.column_widths = [130, 100, 80, 50, 70, 110, 100]
        self.create_table_header(headers)
        
        # Содержимое таблицы
        self.content_frame = ctk.CTkFrame(self.table_frame)
        self.content_frame.pack(fill="both", expand=True)
    
    def create_table_header(self, headers):
        """Создает заголовок таблицы"""
        header_frame = ctk.CTkFrame(self.table_frame)
        header_frame.pack(fill="x")
        
        for header, width in zip(headers, self.column_widths):
            label = ctk.CTkLabel(header_frame, text=header, font=ctk.CTkFont(size=14, weight="bold"), width=width, anchor="w")
            label.pack(side="left", padx=2, pady=10)
    
    def load_varieties(self):
        """Загружает список сортов"""
        # Очищаем содержимое
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        varieties = self.db.get_all_varieties()
        
        for variety in varieties:
            self.create_variety_row(variety)
    
    def create_variety_row(self, variety):
        """Создает строку сорта в таблице"""
        row_frame = ctk.CTkFrame(self.content_frame)
        row_frame.pack(fill="x", pady=2)
        
        sale = variety.get('default_sale_price')
        sale_str = f"{float(sale):.2f}" if sale is not None else "0"
        values = [
            variety['name'],
            str(variety['seeds_per_lot']),
            str(variety['seed_cost_per_gram']),
            str(variety['growing_days']),
            str(variety['base_cost']),
            sale_str
        ]
        
        for value, width in zip(values, self.column_widths):
            label = ctk.CTkLabel(row_frame, text=value, font=ctk.CTkFont(size=14), width=width, anchor="w")
            label.pack(side="left", padx=2, pady=5)
        
        # Кнопки действий
        actions_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        actions_frame.pack(side="right", padx=10)
        
        edit_btn = ctk.CTkButton(
            actions_frame,
            text="✏️",
            width=40,
            command=lambda v=variety: self.show_edit_dialog(v)
        )
        edit_btn.pack(side="left", padx=2)
        
        delete_btn = ctk.CTkButton(
            actions_frame,
            text="🗑️",
            width=40,
            fg_color="red",
            command=lambda v=variety: self.delete_variety(v)
        )
        delete_btn.pack(side="left", padx=2)
    
    def show_add_dialog(self):
        """Показывает диалог добавления сорта"""
        dialog = VarietyDialog(self, self.db, self.load_varieties)
    
    def show_edit_dialog(self, variety):
        """Показывает диалог редактирования сорта"""
        dialog = VarietyDialog(self, self.db, self.load_varieties, variety)
    
    def delete_variety(self, variety):
        """Удаляет сорт"""
        if messagebox.askyesno("Подтверждение", f"Удалить сорт '{variety['name']}'?"):
            if self.db.delete_variety(variety['id']):
                self.load_varieties()
                messagebox.showinfo("Успешно", "Сорт удален")
            else:
                messagebox.showerror("Ошибка", "Не удалось удалить сорт")


class VarietyDialog(ctk.CTkToplevel):
    """Диалог добавления/редактирования сорта"""
    
    def __init__(self, parent, db: Database, refresh_callback, variety=None):
        super().__init__(parent)
        self.db = db
        self.refresh_callback = refresh_callback
        self.variety = variety
        
        self.title("Добавить сорт" if variety is None else "Редактировать сорт")
        self.geometry("500x760")
        
        self.create_widgets()
        
        if variety:
            self.fill_fields(variety)
        
        # Делаем окно модальным (поверх главного)
        self.grab_set()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Название
        ctk.CTkLabel(self, text="Название:").pack(pady=5)
        self.name_entry = ctk.CTkEntry(self, width=300)
        self.name_entry.pack(pady=5)
        
        # Семян на лоток
        ctk.CTkLabel(self, text="Семян на лоток (г):").pack(pady=5)
        self.seeds_entry = ctk.CTkEntry(self, width=300)
        self.seeds_entry.pack(pady=5)
        
        # Цена за грамм
        ctk.CTkLabel(self, text="Цена за грамм (₽):").pack(pady=5)
        self.price_entry = ctk.CTkEntry(self, width=300)
        self.price_entry.pack(pady=5)
        
        # Дней для выращивания
        ctk.CTkLabel(self, text="Дней для выращивания:").pack(pady=5)
        self.growing_entry = ctk.CTkEntry(self, width=300)
        self.growing_entry.pack(pady=5)
        
        # Базовая стоимость
        ctk.CTkLabel(self, text="Базовая стоимость (₽):").pack(pady=5)
        self.base_cost_entry = ctk.CTkEntry(self, width=300)
        self.base_cost_entry.pack(pady=5)
        
        # Фиксированная розничная цена за лоток (из шаблона)
        ctk.CTkLabel(self, text="Цена продажи за лоток (₽), фикс. по шаблону:").pack(pady=5)
        self.sale_price_entry = ctk.CTkEntry(self, width=300)
        self.sale_price_entry.pack(pady=5)
        
        # Высота при сборе
        ctk.CTkLabel(self, text="Высота при сборе (см, опционально):").pack(pady=5)
        self.height_entry = ctk.CTkEntry(self, width=300)
        self.height_entry.pack(pady=5)
        
        # Кнопки
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        save_btn = ctk.CTkButton(
            btn_frame,
            text="Сохранить",
            command=self.save,
            width=120
        )
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Отмена",
            command=self.destroy,
            width=120
        )
        cancel_btn.pack(side="left", padx=5)
    
    def fill_fields(self, variety):
        """Заполняет поля данными сорта"""
        self.name_entry.insert(0, variety['name'])
        self.seeds_entry.insert(0, str(variety['seeds_per_lot']))
        self.price_entry.insert(0, str(variety['seed_cost_per_gram']))
        self.growing_entry.insert(0, str(variety['growing_days']))
        self.base_cost_entry.insert(0, str(variety['base_cost']))
        dsp = variety.get('default_sale_price')
        self.sale_price_entry.insert(0, str(float(dsp)) if dsp is not None else "0")
        if variety.get('harvest_height_cm'):
            self.height_entry.insert(0, str(variety['harvest_height_cm']))
    
    def save(self):
        """Сохраняет сорт"""
        try:
            name = self.name_entry.get().strip()
            seeds = float(self.seeds_entry.get())
            price = float(self.price_entry.get())
            growing_days = int(self.growing_entry.get())
            base_cost = float(self.base_cost_entry.get())
            default_sale_price = float(self.sale_price_entry.get())
            height = self.height_entry.get().strip()
            
            if not name:
                messagebox.showerror("Ошибка", "Введите название сорта")
                return
            
            if default_sale_price < 0:
                messagebox.showerror("Ошибка", "Цена продажи не может быть отрицательной")
                return
            
            harvest_height = float(height) if height else None
            
            if self.variety:
                # Редактирование
                self.db.update_variety(
                    self.variety['id'],
                    name=name,
                    seeds_per_lot=seeds,
                    seed_cost_per_gram=price,
                    growing_days=growing_days,
                    base_cost=base_cost,
                    default_sale_price=default_sale_price,
                    harvest_height_cm=harvest_height
                )
            else:
                # Создание
                self.db.add_variety(
                    name=name,
                    seeds_per_lot=seeds,
                    seed_cost_per_gram=price,
                    growing_days=growing_days,
                    base_cost=base_cost,
                    default_sale_price=default_sale_price,
                    harvest_height_cm=harvest_height
                )
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", "Сорт сохранен")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат данных")
