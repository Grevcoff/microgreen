import customtkinter as ctk
from datetime import datetime
from tkinter import messagebox


class BulkSellDialog(ctk.CTkToplevel):
    """Диалог массовой продажи нескольких лотков"""
    
    def __init__(self, master, db, refresh_callback):
        super().__init__(master)
        self.db = db
        self.refresh_callback = refresh_callback
        self.selected_lots = {}  # {lot_id: lot_data}
        
        self.title("Массовая продажа")
        self.geometry("900x700")
        
        self.create_widgets()
        
        # Делаем окно модальным (поверх главного)
        self.grab_set()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Заголовок
        title_label = ctk.CTkLabel(self, text="Массовая продажа лотков", 
                                   font=ctk.CTkFont(size=20, weight="bold"))
        title_label.pack(pady=20)
        
        # Фрейм выбора покупателя
        buyer_frame = ctk.CTkFrame(self)
        buyer_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(buyer_frame, text="Покупатель:", font=ctk.CTkFont(size=14)).pack(side="left", padx=5)
        
        buyers = self.db.get_all_buyers()
        buyer_names = [b['name'] for b in buyers]
        self.buyer_combo = ctk.CTkComboBox(buyer_frame, values=buyer_names, width=200)
        self.buyer_combo.pack(side="left", padx=5)
        if buyer_names:
            self.buyer_combo.set(buyer_names[0])
        
        # Фрейм с таблицей лотков
        lots_frame = ctk.CTkFrame(self)
        lots_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Заголовки таблицы
        headers = ["   ", "Код", "Культура", "Себестоимость", "Цена продажи", "Прибыль"]
        header_frame = ctk.CTkFrame(lots_frame)
        header_frame.pack(fill="x")
        
        column_widths = [30, 100, 150, 120, 120, 120]
        for header, width in zip(headers, column_widths):
            label = ctk.CTkLabel(header_frame, text=header, font=ctk.CTkFont(size=12, weight="bold"), 
                               width=width, anchor="w")
            label.pack(side="left", padx=2, pady=5)
        
        # Список лотков
        self.lots_scroll = ctk.CTkScrollableFrame(lots_frame)
        self.lots_scroll.pack(fill="both", expand=True, pady=10)
        
        self.load_ready_lots()
        
        # Итоговая информация
        self.total_cost_label = ctk.CTkLabel(self, text="Общая себестоимость: 0.00 ₽", 
                                             font=ctk.CTkFont(size=14))
        self.total_cost_label.pack(pady=5)
        
        self.total_price_label = ctk.CTkLabel(self, text="Общая цена: 0.00 ₽", 
                                             font=ctk.CTkFont(size=14))
        self.total_price_label.pack(pady=5)
        
        self.total_profit_label = ctk.CTkLabel(self, text="Общая прибыль: 0.00 ₽", 
                                              font=ctk.CTkFont(size=14))
        self.total_profit_label.pack(pady=5)
        
        # Кнопки действий
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(pady=20)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Отмена", command=self.destroy,
                                  width=120)
        cancel_btn.pack(side="left", padx=5)
        
        save_btn = ctk.CTkButton(button_frame, text="Продать", command=self.save,
                               width=120, fg_color="#2CC985")
        save_btn.pack(side="left", padx=5)
    
    def load_ready_lots(self):
        """Загружает готовые к продаже лотки"""
        lots = self.db.get_lots_filtered(status='ready')
        
        for lot in lots:
            self.create_lot_row(lot)
    
    def create_lot_row(self, lot):
        """Создает строку лотка"""
        row_frame = ctk.CTkFrame(self.lots_scroll)
        row_frame.pack(fill="x", pady=2)
        
        # Чекбокс выбора - в отдельной ячейке
        checkbox_frame = ctk.CTkFrame(row_frame, width=30)
        checkbox_frame.pack(side="left", padx=2, pady=3)
        checkbox = ctk.CTkCheckBox(checkbox_frame, text="", width=30)
        checkbox.pack()
        checkbox.configure(command=lambda l=lot: self.toggle_lot(l, checkbox))
        
        # Данные
        variety = self.db.get_variety_by_id(lot['variety_id'])
        variety_name = variety['name'] if variety else "Неизвестно"
        
        # Код лотка - в отдельной ячейке
        code_frame = ctk.CTkFrame(row_frame, width=100)
        code_frame.pack(side="left", padx=2, pady=3)
        lot_code = str(lot['lot_code']) if lot['lot_code'] else ''
        code_label = ctk.CTkLabel(code_frame, text=lot_code, font=ctk.CTkFont(size=12), 
                                   width=100, anchor="w")
        code_label.pack()
        
        # Культура - в отдельной ячейке
        variety_frame = ctk.CTkFrame(row_frame, width=150)
        variety_frame.pack(side="left", padx=2, pady=3)
        variety_label = ctk.CTkLabel(variety_frame, text=variety_name, font=ctk.CTkFont(size=12), 
                                     width=150, anchor="w")
        variety_label.pack()
        
        # Себестоимость - в отдельной ячейке
        cost_frame = ctk.CTkFrame(row_frame, width=120)
        cost_frame.pack(side="left", padx=2, pady=3)
        cost_label = ctk.CTkLabel(cost_frame, text=f"{lot['total_cost']:.2f} ₽" if lot['total_cost'] else '-', 
                                    font=ctk.CTkFont(size=12), width=120, anchor="w")
        cost_label.pack()
        
        # Поле цены - в отдельной ячейке
        price_frame = ctk.CTkFrame(row_frame, width=120)
        price_frame.pack(side="left", padx=2, pady=3)
        price_entry = ctk.CTkEntry(price_frame, width=120)
        if lot['sale_price']:
            price_entry.insert(0, str(lot['sale_price']))
        else:
            dsp = variety.get('default_sale_price')
            dsp = float(dsp) if dsp is not None else 0
            if dsp > 0:
                price_entry.insert(0, str(dsp))
        price_entry.pack()
        lot['price_entry'] = price_entry
        
        # Прибыль - в отдельной ячейке
        profit_frame = ctk.CTkFrame(row_frame, width=120)
        profit_frame.pack(side="left", padx=2, pady=3)
        profit = lot['profit'] if lot['profit'] else 0
        profit_label = ctk.CTkLabel(profit_frame, text=f"{profit:.2f} ₽", font=ctk.CTkFont(size=12),
                                   width=120, anchor="w")
        profit_label.pack()
        lot['profit_label'] = profit_label
        
        # Привязка события изменения цены
        price_entry.bind("<KeyRelease>", lambda e, l=lot: self.on_price_change(l))
    
    def toggle_lot(self, lot, checkbox):
        """Переключает выбор лотка"""
        if checkbox.get():
            self.selected_lots[lot['id']] = lot
        else:
            if lot['id'] in self.selected_lots:
                del self.selected_lots[lot['id']]
        
        self.update_totals()
    
    def on_price_change(self, lot):
        """Обрабатывает изменение цены"""
        try:
            price = float(lot['price_entry'].get()) if lot['price_entry'].get() else 0
            cost = lot['total_cost'] if lot['total_cost'] else 0
            profit = price - cost
            lot['profit_label'].configure(text=f"{profit:.2f} ₽")
            self.update_totals()
        except ValueError:
            pass
    
    def update_totals(self):
        """Обновляет итоговую информацию"""
        total_cost = 0
        total_price = 0
        total_profit = 0
        
        for lot in self.selected_lots.values():
            cost = lot['total_cost'] if lot['total_cost'] else 0
            price = float(lot['price_entry'].get()) if lot['price_entry'].get() else 0
            profit = price - cost
            
            total_cost += cost
            total_price += price
            total_profit += profit
        
        self.total_cost_label.configure(text=f"Общая себестоимость: {total_cost:.2f} ₽")
        self.total_price_label.configure(text=f"Общая цена: {total_price:.2f} ₽")
        self.total_profit_label.configure(text=f"Общая прибыль: {total_profit:.2f} ₽")
    
    def save(self):
        """Сохраняет массовую продажу"""
        if not self.selected_lots:
            messagebox.showerror("Ошибка", "Выберите хотя бы один лоток")
            return
        
        buyer_name = self.buyer_combo.get()
        if not buyer_name:
            messagebox.showerror("Ошибка", "Выберите покупателя")
            return
        
        try:
            sale_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            for lot in self.selected_lots.values():
                price = float(lot['price_entry'].get()) if lot['price_entry'].get() else 0
                
                if price <= 0:
                    messagebox.showerror("Ошибка", f"Укажите цену для лота {lot['lot_code']}")
                    return
                
                # Обновляем лоток
                self.db.update_lot_finances(
                    lot['id'],
                    sale_price=price,
                    buyer_name=buyer_name
                )
                
                # Обновляем статус
                self.db.update_lot_status(lot['id'], 'sold', sale_datetime)
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", f"Продано {len(self.selected_lots)} лотков")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат цены")
