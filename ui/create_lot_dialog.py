import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime, timedelta
from database import Database


class CreateLotDialog(ctk.CTkToplevel):
    """Модальное окно создания нового лотка (ОКНО 2)"""
    
    def __init__(self, parent, db: Database, refresh_callback):
        super().__init__(parent)
        self.db = db
        self.refresh_callback = refresh_callback
        
        self.title("Создание лотка")
        self.geometry("600x600")
        
        self.create_widgets()
        self.load_varieties()
        self.update_calculations()
        
        # Делаем окно модальным (поверх главного)
        self.grab_set()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Культура
        ctk.CTkLabel(self, text="Культура:", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)
        self.variety_combo = ctk.CTkComboBox(self, width=400, command=self.on_variety_change)
        self.variety_combo.pack(pady=5)
        
        # Дата посева
        ctk.CTkLabel(self, text="Дата посева:", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)
        self.sow_datetime = ctk.CTkEntry(self, width=400)
        self.sow_datetime.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.sow_datetime.pack(pady=5)
        
        # Количество лотков
        ctk.CTkLabel(self, text="Количество лотков:", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)
        self.quantity_entry = ctk.CTkEntry(self, width=400)
        self.quantity_entry.insert(0, "1")
        self.quantity_entry.pack(pady=5)
        self.quantity_entry.bind("<KeyRelease>", self.on_quantity_change)
        
        # Разделитель
        separator = ctk.CTkFrame(self, height=2)
        separator.pack(fill="x", pady=20)
        
        # Автоматический расчет
        ctk.CTkLabel(self, text="Автоматический расчет:", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        
        self.calc_frame = ctk.CTkFrame(self)
        self.calc_frame.pack(pady=10, padx=20, fill="x")
        
        self.cost_label = ctk.CTkLabel(self.calc_frame, text="Себестоимость 1 лотка: - ₽", 
                                      font=ctk.CTkFont(size=14))
        self.cost_label.pack(pady=5)
        
        self.total_cost_label = ctk.CTkLabel(self.calc_frame, text="Общая себестоимость: - ₽", 
                                            font=ctk.CTkFont(size=14))
        self.total_cost_label.pack(pady=5)
        
        self.harvest_date_label = ctk.CTkLabel(self.calc_frame, text="Ожидаемая дата сбора: -", 
                                               font=ctk.CTkFont(size=14))
        self.harvest_date_label.pack(pady=5)
        
        self.expected_profit_label = ctk.CTkLabel(self.calc_frame, text="Ожидаемая прибыль: - ₽", 
                                                 font=ctk.CTkFont(size=14))
        self.expected_profit_label.pack(pady=5)
        
        # Кнопки
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        create_btn = ctk.CTkButton(
            btn_frame,
            text="Создать",
            command=self.create_lot,
            width=150,
            height=40,
            fg_color="#4CAF50"
        )
        create_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Отмена",
            command=self.destroy,
            width=150,
            height=40
        )
        cancel_btn.pack(side="left", padx=10)
    
    def load_varieties(self):
        """Загружает список сортов"""
        varieties = self.db.get_all_varieties()
        self.variety_combo.configure(values=[v['name'] for v in varieties])
        if varieties:
            self.variety_combo.set(varieties[0]['name'])
    
    def on_variety_change(self, value):
        """Обработчик изменения сорта"""
        self.update_calculations()
    
    def on_quantity_change(self, event):
        """Обработчик изменения количества"""
        self.update_calculations()
    
    def update_calculations(self):
        """Обновляет расчеты"""
        variety_name = self.variety_combo.get()
        if not variety_name:
            return
        
        variety = next((v for v in self.db.get_all_varieties() if v['name'] == variety_name), None)
        if not variety:
            return
        
        try:
            quantity = int(self.quantity_entry.get())
        except ValueError:
            quantity = 1
        
        # Расчет себестоимости 1 лотка
        seed_cost = variety['seeds_per_lot'] * variety['seed_cost_per_gram']
        cost_per_lot = variety['base_cost'] + seed_cost
        
        # Общая себестоимость
        total_cost = cost_per_lot * quantity
        
        # Ожидаемая дата сбора
        sow_date = datetime.strptime(self.sow_datetime.get(), "%Y-%m-%d %H:%M:%S")
        total_days = variety['growing_days']
        harvest_date = sow_date + timedelta(days=total_days)
        
        # Ожидаемая прибыль по фикс. цене из шаблона сорта
        template_price = float(variety.get("default_sale_price") or 0)
        profit_line = ""
        if template_price > 0:
            expected_profit = (template_price - cost_per_lot) * quantity
            profit_line = f"Ожидаемая прибыль (цена из шаблона {template_price:.2f}₽ за лоток): {expected_profit:.2f} ₽"
        else:
            profit_line = "Ожидаемая прибыль: укажите «Цену продажи» в шаблоне сорта"
        
        # Обновляем метки
        self.cost_label.configure(text=f"Себестоимость 1 лотка: {cost_per_lot:.2f} ₽")
        self.total_cost_label.configure(text=f"Общая себестоимость: {total_cost:.2f} ₽")
        self.harvest_date_label.configure(text=f"Ожидаемая дата сбора: {harvest_date.strftime('%d.%m.%Y')}")
        self.expected_profit_label.configure(text=profit_line)
        
        self.current_variety = variety
        self.current_cost_per_lot = cost_per_lot
    
    def create_lot(self):
        """Создает лоток"""
        try:
            variety_name = self.variety_combo.get()
            sow_datetime = self.sow_datetime.get().strip()
            quantity = int(self.quantity_entry.get())
            
            if not variety_name:
                messagebox.showerror("Ошибка", "Выберите культуру")
                return
            
            if quantity < 1:
                messagebox.showerror("Ошибка", "Количество должно быть не менее 1")
                return
            
            # Находим ID сорта
            variety = next((v for v in self.db.get_all_varieties() if v['name'] == variety_name), None)
            if not variety:
                messagebox.showerror("Ошибка", "Сорт не найден")
                return
            
            # Создаем указанное количество лотков с автогенерацией кода
            for i in range(quantity):
                lot_code = self.db.generate_lot_code()
                self.db.add_lot(variety['id'], sow_datetime, 
                              f"Партия из {quantity} лотков, лоток {i+1}",
                              lot_code=lot_code)
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", f"Создано {quantity} лотков")
            
        except ValueError as e:
            messagebox.showerror("Ошибка", f"Неверный формат данных:\n{str(e)}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось создать лоток:\n{str(e)}")
