import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime, timedelta
from database import Database
from models import Lot


class LotCardDialog(ctk.CTkToplevel):
    """Карточка лотка (ОКНО 3)"""
    
    def __init__(self, parent, db: Database, lot, refresh_callback):
        super().__init__(parent)
        self.db = db
        self.lot = lot
        self.refresh_callback = refresh_callback
        
        self.title(f"Лоток {lot['lot_code']}")
        self.geometry("700x800")
        
        self.variety = self.db.get_variety_by_id(lot['variety_id'])
        
        self.create_widgets()
        self.load_lot_data()
        self.start_timer()
        
        # Делаем окно модальным (поверх главного)
        self.grab_set()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Верхняя панель - информация (не редактируется)
        info_frame = ctk.CTkFrame(self)
        info_frame.pack(fill="x", pady=10, padx=10)
        
        # Код и культура
        self.code_label = ctk.CTkLabel(info_frame, text="", font=ctk.CTkFont(size=16, weight="bold"))
        self.code_label.pack(pady=5)
        
        self.status_label = ctk.CTkLabel(info_frame, text="", font=ctk.CTkFont(size=14))
        self.status_label.pack(pady=5)
        
        # Таймер
        self.timer_label = ctk.CTkLabel(info_frame, text="", font=ctk.CTkFont(size=18, weight="bold"), 
                                         text_color="#2196F3")
        self.timer_label.pack(pady=10)
        
        # Центральная панель - редактируемые поля
        edit_frame = ctk.CTkFrame(self)
        edit_frame.pack(fill="both", expand=True, pady=10, padx=10)
        
        # Себестоимость
        ctk.CTkLabel(edit_frame, text="Базовая себестоимость (₽):", font=ctk.CTkFont(size=12)).pack(pady=5)
        self.base_cost_entry = ctk.CTkEntry(edit_frame, width=200)
        self.base_cost_entry.pack(pady=5)
        
        # Дополнительные затраты
        ctk.CTkLabel(edit_frame, text="Дополнительные затраты (₽):", font=ctk.CTkFont(size=12)).pack(pady=5)
        self.extra_cost_entry = ctk.CTkEntry(edit_frame, width=200)
        self.extra_cost_entry.pack(pady=5)
        
        extra_cost_frame = ctk.CTkFrame(edit_frame, fg_color="transparent")
        extra_cost_frame.pack(pady=5)
        
        ctk.CTkButton(extra_cost_frame, text="+ Добавить", width=100, height=30,
                     command=self.add_extra_cost).pack(side="left", padx=5)
        
        # Итого себестоимость
        self.total_cost_label = ctk.CTkLabel(edit_frame, text="Итого себестоимость: - ₽", 
                                            font=ctk.CTkFont(size=14, weight="bold"))
        self.total_cost_label.pack(pady=10)
        
        # Цена продажи
        ctk.CTkLabel(edit_frame, text="Цена продажи (₽):", font=ctk.CTkFont(size=12)).pack(pady=5)
        self.sale_price_entry = ctk.CTkEntry(edit_frame, width=200)
        self.sale_price_entry.pack(pady=5)
        self.sale_price_entry.bind("<KeyRelease>", self.on_price_change)
        
        # Покупатель
        ctk.CTkLabel(edit_frame, text="Покупатель:", font=ctk.CTkFont(size=12)).pack(pady=5)
        buyer_frame = ctk.CTkFrame(edit_frame, fg_color="transparent")
        buyer_frame.pack(pady=5)
        
        self.buyer_combo = ctk.CTkComboBox(buyer_frame, width=200)
        self.buyer_combo.pack(side="left", padx=5)
        
        ctk.CTkButton(buyer_frame, text="+ Новый", width=80, height=30,
                     command=self.add_buyer).pack(side="left", padx=5)
        
        # Прибыль и маржа
        self.profit_label = ctk.CTkLabel(edit_frame, text="Прибыль: - ₽", 
                                         font=ctk.CTkFont(size=14))
        self.profit_label.pack(pady=5)
        
        self.margin_label = ctk.CTkLabel(edit_frame, text="Маржа: - %", 
                                         font=ctk.CTkFont(size=14))
        self.margin_label.pack(pady=5)
        
        # Заметки
        ctk.CTkLabel(edit_frame, text="Заметки:", font=ctk.CTkFont(size=12)).pack(pady=5)
        self.notes_text = ctk.CTkTextbox(edit_frame, width=400, height=80)
        self.notes_text.pack(pady=5)
        
        # Нижняя панель - кнопки действий
        action_frame = ctk.CTkFrame(self)
        action_frame.pack(fill="x", pady=10, padx=10)
        
        buttons = [
            ("🌱 В темноту", self.to_dark),
            ("💡 На свет", self.to_light),
            ("✅ Собрать", self.harvest),
            ("💰 Продать", self.sell),
            ("❌ Списать", self.writeoff),
            ("💾 Сохранить", self.save, "#4CAF50"),
            ("✖️ Закрыть", self.destroy, "#F44336")
        ]
        
        for i, (text, command, *color) in enumerate(buttons):
            fg_color = color[0] if color else None
            btn = ctk.CTkButton(action_frame, text=text, command=command, 
                              width=120, height=40, fg_color=fg_color)
            btn.grid(row=i//4, column=i%4, padx=5, pady=5)
    
    def load_lot_data(self):
        """Загружает данные лотка"""
        variety = self.db.get_variety_by_id(self.lot['variety_id'])
        variety_name = variety['name'] if variety else "Неизвестно"
        
        self.code_label.configure(text=f"{self.lot['lot_code']} | {variety_name}")
        self.status_label.configure(text=f"Посев: {self.lot['sow_datetime'][:10]} | Статус: {Lot.STATUS_LABELS.get(self.lot['status'], self.lot['status'])}")
        
        # Загружаем покупателей
        buyers = self.db.get_all_buyers()
        self.buyer_combo.configure(values=[b['name'] for b in buyers])
        if self.lot.get('buyer_name'):
            self.buyer_combo.set(self.lot['buyer_name'])
        
        # Заполняем поля
        self.base_cost_entry.insert(0, str(self.lot['base_cost']))
        if self.lot['extra_cost']:
            self.extra_cost_entry.insert(0, str(self.lot['extra_cost']))
        if self.lot.get('sale_price') is not None:
            self.sale_price_entry.insert(0, str(self.lot['sale_price']))
        elif self.variety:
            dsp = float(self.variety.get('default_sale_price') or 0)
            if dsp > 0:
                self.sale_price_entry.insert(0, str(dsp))
        if self.lot['notes']:
            self.notes_text.insert("1.0", self.lot['notes'])
        
        self.update_financials()
    
    def start_timer(self):
        """Запускает таймер"""
        self.update_timer()
    
    def update_timer(self):
        """Обновляет таймер"""
        if not self.winfo_exists():
            return
        
        sow_date = datetime.strptime(self.lot['sow_datetime'], "%Y-%m-%d %H:%M:%S")
        now = datetime.now()
        elapsed = now - sow_date
        
        days = elapsed.days
        hours = elapsed.seconds // 3600
        
        # Расчет оставшихся дней
        days_left = None
        if self.variety:
            total_days = self.variety['growing_days']
            days_left = total_days - days
        
        if days_left is not None and days_left > 0:
            self.timer_label.configure(text=f"Прошло: {days} дн {hours} ч | Осталось: {days_left} дн")
        elif days_left is not None and days_left <= 0:
            self.timer_label.configure(text=f"Прошло: {days} дн {hours} ч | ГОТОВО К СБОРУ", text_color="#4CAF50")
        else:
            self.timer_label.configure(text=f"Прошло: {days} дн {hours} ч")
        
        self.after(60000, self.update_timer)  # Обновление каждую минуту
    
    def on_price_change(self, event):
        """Обработчик изменения цены"""
        self.update_financials()
    
    def update_financials(self):
        """Обновляет финансовые расчеты"""
        try:
            base_cost = float(self.base_cost_entry.get())
            extra_cost = float(self.extra_cost_entry.get()) if self.extra_cost_entry.get() else 0
            total_cost = base_cost + extra_cost
            
            self.total_cost_label.configure(text=f"Итого себестоимость: {total_cost:.2f} ₽")
            
            sale_price = float(self.sale_price_entry.get()) if self.sale_price_entry.get() else None
            if sale_price:
                profit = sale_price - total_cost
                margin = (profit / sale_price) * 100 if sale_price > 0 else 0
                
                profit_color = "green" if profit > 0 else "red"
                self.profit_label.configure(text=f"Прибыль: {profit:.2f} ₽", text_color=profit_color)
                self.margin_label.configure(text=f"Маржа: {margin:.1f}%")
            else:
                self.profit_label.configure(text="Прибыль: - ₽")
                self.margin_label.configure(text="Маржа: - %")
        except ValueError:
            pass
    
    def add_extra_cost(self):
        """Добавляет дополнительную затрату"""
        messagebox.showinfo("Информация", "Функция добавления категорий затрат в разработке")
    
    def add_buyer(self):
        """Добавляет нового покупателя"""
        from ui.buyers_window import BuyerDialog
        dialog = BuyerDialog(self, self.db, self.load_buyers)
    
    def load_buyers(self):
        """Загружает список покупателей"""
        buyers = self.db.get_all_buyers()
        self.buyer_combo.configure(values=[b['name'] for b in buyers])
    
    def to_dark(self):
        """Переводит в темноту"""
        self.db.update_lot_status(self.lot['id'], 'dark')
        self.refresh_callback()
        self.destroy()
        messagebox.showinfo("Успешно", "Лоток переведен в темноту")
    
    def to_light(self):
        """Переводит на свет"""
        self.db.update_lot_status(self.lot['id'], 'light')
        self.refresh_callback()
        self.destroy()
        messagebox.showinfo("Успешно", "Лоток переведен на свет")
    
    def harvest(self):
        """Подтверждает сбор"""
        # Валидация действия
        valid, error = self.db.validate_action(self.lot, 'harvest')
        if not valid:
            messagebox.showerror("Ошибка", error)
            return
        
        self.db.update_lot_status(self.lot['id'], 'harvested', datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.refresh_callback()
        self.destroy()
        messagebox.showinfo("Успешно", "Сбор подтвержден")
    
    def sell(self):
        """Продает лоток"""
        # Валидация действия
        valid, error = self.db.validate_action(self.lot, 'sell')
        if not valid:
            messagebox.showerror("Ошибка", error)
            return
        
        try:
            sale_price = float(self.sale_price_entry.get())
            if not sale_price:
                messagebox.showerror("Ошибка", "Укажите цену продажи")
                return
            
            buyer_name = self.buyer_combo.get()
            
            self.db.update_lot_finances(
                self.lot['id'],
                extra_cost=float(self.extra_cost_entry.get()) if self.extra_cost_entry.get() else None,
                sale_price=sale_price,
                buyer_name=buyer_name if buyer_name else None
            )
            
            self.db.update_lot_status(self.lot['id'], 'sold', datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", "Лоток продан")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат цены")
    
    def writeoff(self):
        """Списывает лоток"""
        # Валидация действия
        valid, error = self.db.validate_action(self.lot, 'writeoff')
        if not valid:
            messagebox.showerror("Ошибка", error)
            return
        
        from ui.writeoff_dialog import WriteoffDialog
        dialog = WriteoffDialog(self, self.db, self.lot, self.refresh_callback)
    
    def save(self):
        """Сохраняет изменения"""
        try:
            extra_cost = float(self.extra_cost_entry.get()) if self.extra_cost_entry.get() else None
            sale_price = float(self.sale_price_entry.get()) if self.sale_price_entry.get() else None
            buyer_name = self.buyer_combo.get() if self.buyer_combo.get() else None
            notes = self.notes_text.get("1.0", "end").strip()
            
            self.db.update_lot_finances(
                self.lot['id'],
                extra_cost=extra_cost,
                sale_price=sale_price,
                buyer_name=buyer_name
            )
            
            # Обновляем заметки отдельно
            cursor = self.db.conn.cursor()
            cursor.execute("UPDATE lots SET notes = ? WHERE id = ?", (notes, self.lot['id']))
            self.db.conn.commit()
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", "Изменения сохранены")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат числовых данных")
