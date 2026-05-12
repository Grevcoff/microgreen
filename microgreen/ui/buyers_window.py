import customtkinter as ctk
from tkinter import messagebox
from database import Database


class BuyersWindow(ctk.CTkFrame):
    """Окно управления покупателями"""
    
    def __init__(self, master, db: Database):
        super().__init__(master)
        self.db = db
        
        self.pack(fill="both", expand=True)
        self.create_ui()
        self.load_buyers()
    
    def create_ui(self):
        """Создает интерфейс"""
        # Заголовок
        title = ctk.CTkLabel(
            self,
            text="Управление покупателями",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=20)
        
        # Кнопка добавления
        add_btn = ctk.CTkButton(
            self,
            text="+ Добавить покупателя",
            command=self.show_add_dialog,
            height=50,
            width=200
        )
        add_btn.pack(pady=10)
        
        # Таблица покупателей
        self.table_frame = ctk.CTkFrame(self)
        self.table_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Заголовки таблицы
        headers = ["Название", "Контакт", "Тип", "Действия"]
        self.column_widths = [200, 200, 100, 100]  # Фиксированные ширины столбцов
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
    
    def load_buyers(self):
        """Загружает список покупателей"""
        # Очищаем содержимое
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        buyers = self.db.get_all_buyers()
        
        for buyer in buyers:
            self.create_buyer_row(buyer)
    
    def create_buyer_row(self, buyer):
        """Создает строку покупателя в таблице"""
        row_frame = ctk.CTkFrame(self.content_frame)
        row_frame.pack(fill="x", pady=2)
        
        buyer_type = "Опт" if buyer['is_wholesale'] else "Розница"
        
        values = [
            buyer['name'],
            buyer['contact'] or '-',
            buyer_type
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
            command=lambda b=buyer: self.show_edit_dialog(b)
        )
        edit_btn.pack(side="left", padx=2)
        
        delete_btn = ctk.CTkButton(
            actions_frame,
            text="🗑️",
            width=40,
            fg_color="red",
            command=lambda b=buyer: self.delete_buyer(b)
        )
        delete_btn.pack(side="left", padx=2)
    
    def show_add_dialog(self):
        """Показывает диалог добавления покупателя"""
        dialog = BuyerDialog(self, self.db, self.load_buyers)
    
    def show_edit_dialog(self, buyer):
        """Показывает диалог редактирования покупателя"""
        dialog = BuyerDialog(self, self.db, self.load_buyers, buyer)
    
    def delete_buyer(self, buyer):
        """Удаляет покупателя"""
        if messagebox.askyesno("Подтверждение", f"Удалить покупателя '{buyer['name']}'?"):
            if self.db.delete_buyer(buyer['id']):
                self.load_buyers()
                messagebox.showinfo("Успешно", "Покупатель удален")
            else:
                messagebox.showerror("Ошибка", "Не удалось удалить покупателя")


class BuyerDialog(ctk.CTkToplevel):
    """Диалог добавления/редактирования покупателя"""
    
    def __init__(self, parent, db: Database, refresh_callback, buyer=None):
        super().__init__(parent)
        self.db = db
        self.refresh_callback = refresh_callback
        self.buyer = buyer
        
        self.title("Добавить покупателя" if buyer is None else "Редактировать покупателя")
        self.geometry("400x350")
        
        self.create_widgets()
        
        if buyer:
            self.fill_fields(buyer)
        
        # Делаем окно модальным (поверх главного)
        self.grab_set()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Название
        ctk.CTkLabel(self, text="Название:").pack(pady=5)
        self.name_entry = ctk.CTkEntry(self, width=300)
        self.name_entry.pack(pady=5)
        
        # Контакт
        ctk.CTkLabel(self, text="Контакт (телефон/почта):").pack(pady=5)
        self.contact_entry = ctk.CTkEntry(self, width=300)
        self.contact_entry.pack(pady=5)
        
        # Тип
        ctk.CTkLabel(self, text="Тип:").pack(pady=5)
        self.type_switch = ctk.CTkSwitch(
            self,
            text="Оптовый покупатель",
            width=200
        )
        self.type_switch.pack(pady=5)
        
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
    
    def fill_fields(self, buyer):
        """Заполняет поля данными покупателя"""
        self.name_entry.insert(0, buyer['name'])
        if buyer['contact']:
            self.contact_entry.insert(0, buyer['contact'])
        if buyer['is_wholesale']:
            self.type_switch.select()
        else:
            self.type_switch.deselect()
    
    def save(self):
        """Сохраняет покупателя"""
        try:
            name = self.name_entry.get().strip()
            contact = self.contact_entry.get().strip() or None
            is_wholesale = self.type_switch.get()
            
            if not name:
                messagebox.showerror("Ошибка", "Введите название покупателя")
                return
            
            if self.buyer:
                # Редактирование
                self.db.update_buyer(
                    self.buyer['id'],
                    name=name,
                    contact=contact,
                    is_wholesale=is_wholesale
                )
            else:
                # Добавление
                self.db.add_buyer(name, contact, is_wholesale)
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", "Покупатель сохранен")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить покупателя:\n{str(e)}")
