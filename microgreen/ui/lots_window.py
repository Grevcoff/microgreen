import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from database import Database
from models import Lot


class LotsWindow(ctk.CTkFrame):
    """Окно управления партиями"""
    
    def __init__(self, master, db: Database):
        super().__init__(master)
        self.db = db
        
        self.pack(fill="both", expand=True)
        self.create_ui()
        self.load_lots()
    
    def create_ui(self):
        """Создает интерфейс"""
        # Заголовок
        title = ctk.CTkLabel(
            self,
            text="Управление партиями",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=20)
        
        # Панель фильтров и действий
        control_frame = ctk.CTkFrame(self)
        control_frame.pack(pady=10, fill="x", padx=20)
        
        # Фильтр по статусу
        ctk.CTkLabel(control_frame, text="Статус:").pack(side="left", padx=5)
        self.status_filter = ctk.CTkComboBox(
            control_frame,
            values=["Все"] + list(Lot.STATUS_LABELS.values()),
            width=150,
            command=self.on_filter_change
        )
        self.status_filter.set("Все")
        self.status_filter.pack(side="left", padx=5)
        
        # Кнопка добавления
        add_btn = ctk.CTkButton(
            control_frame,
            text="+ Новая партия",
            command=self.show_add_dialog,
            height=40,
            width=150
        )
        add_btn.pack(side="right", padx=5)
        
        # Таблица партий
        self.table_frame = ctk.CTkFrame(self)
        self.table_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        # Заголовки таблицы
        headers = ["Код", "Сорт", "Статус", "Посев", "Дней", "Стоимость", "Прибыль", "Действия"]
        self.create_table_header(headers)
        
        # Содержимое таблицы
        self.content_frame = ctk.CTkFrame(self.table_frame)
        self.content_frame.pack(fill="both", expand=True)
    
    def create_table_header(self, headers):
        """Создает заголовок таблицы"""
        header_frame = ctk.CTkFrame(self.table_frame)
        header_frame.pack(fill="x")
        
        for i, header in enumerate(headers):
            label = ctk.CTkLabel(header_frame, text=header, font=ctk.CTkFont(size=14, weight="bold"))
            label.pack(side="left", padx=10, pady=10)
    
    def load_lots(self, status_filter=None):
        """Загружает список партий"""
        # Очищаем содержимое
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        if status_filter and status_filter != "Все":
            # Конвертируем русское название в английский статус
            status_map = {v: k for k, v in Lot.STATUS_LABELS.items()}
            status = status_map.get(status_filter)
            lots = self.db.get_all_lots(status)
        else:
            lots = self.db.get_all_lots()
        
        for lot in lots:
            self.create_lot_row(lot)
    
    def on_filter_change(self, value):
        """Обработчик изменения фильтра"""
        self.load_lots(value)
    
    def create_lot_row(self, lot):
        """Создает строку партии в таблице"""
        row_frame = ctk.CTkFrame(self.content_frame)
        row_frame.pack(fill="x", pady=2)
        
        lot_model = Lot(**lot)
        status_label = Lot.STATUS_LABELS.get(lot['status'], lot['status'])
        
        values = [
            lot['lot_code'],
            lot.get('variety_name', ''),
            status_label,
            lot['sow_datetime'][:10] if lot['sow_datetime'] else '',
            str(lot_model.days_since_sow),
            f"{lot['total_cost']:.2f} ₽" if lot['total_cost'] else '-',
            f"{lot['profit']:.2f} ₽" if lot['profit'] else '-'
        ]
        
        for value in values:
            label = ctk.CTkLabel(row_frame, text=value, font=ctk.CTkFont(size=14))
            label.pack(side="left", padx=10, pady=5)
        
        # Кнопки действий
        actions_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        actions_frame.pack(side="right", padx=10)
        
        # Кнопка изменения статуса
        status_btn = ctk.CTkButton(
            actions_frame,
            text="🔄",
            width=40,
            command=lambda l=lot: self.show_status_dialog(l)
        )
        status_btn.pack(side="left", padx=2)
        
        # Кнопка редактирования финансов
        finance_btn = ctk.CTkButton(
            actions_frame,
            text="💰",
            width=40,
            command=lambda l=lot: self.show_finance_dialog(l)
        )
        finance_btn.pack(side="left", padx=2)
        
        # Кнопка удаления
        delete_btn = ctk.CTkButton(
            actions_frame,
            text="🗑️",
            width=40,
            fg_color="red",
            command=lambda l=lot: self.delete_lot(l)
        )
        delete_btn.pack(side="left", padx=2)
    
    def show_add_dialog(self):
        """Показывает диалог добавления партии"""
        dialog = LotDialog(self, self.db, self.load_lots)
    
    def show_status_dialog(self, lot):
        """Показывает диалог изменения статуса"""
        dialog = LotStatusDialog(self, self.db, self.load_lots, lot)
    
    def show_finance_dialog(self, lot):
        """Показывает диалог редактирования финансов"""
        dialog = LotFinanceDialog(self, self.db, self.load_lots, lot)
    
    def delete_lot(self, lot):
        """Удаляет партию"""
        if messagebox.askyesno("Подтверждение", f"Удалить партию '{lot['lot_code']}'?"):
            if self.db.delete_lot(lot['id']):
                self.load_lots()
                messagebox.showinfo("Успешно", "Партия удалена")
            else:
                messagebox.showerror("Ошибка", "Не удалось удалить партию")


class LotDialog(ctk.CTkToplevel):
    """Диалог добавления партии"""
    
    def __init__(self, parent, db: Database, refresh_callback):
        super().__init__(parent)
        self.db = db
        self.refresh_callback = refresh_callback
        
        self.title("Новая партия")
        self.geometry("500x400")
        
        self.create_widgets()
        self.load_varieties()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Сорт
        ctk.CTkLabel(self, text="Сорт:").pack(pady=5)
        self.variety_combo = ctk.CTkComboBox(self, width=300)
        self.variety_combo.pack(pady=5)
        
        # Дата посева
        ctk.CTkLabel(self, text="Дата и время посева:").pack(pady=5)
        self.sow_datetime = ctk.CTkEntry(self, width=300)
        self.sow_datetime.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.sow_datetime.pack(pady=5)
        
        # Заметки
        ctk.CTkLabel(self, text="Заметки (опционально):").pack(pady=5)
        self.notes_entry = ctk.CTkTextbox(self, width=300, height=100)
        self.notes_entry.pack(pady=5)
        
        # Кнопки
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        save_btn = ctk.CTkButton(
            btn_frame,
            text="Создать",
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
    
    def load_varieties(self):
        """Загружает список сортов"""
        varieties = self.db.get_all_varieties()
        self.variety_combo.configure(values=[v['name'] for v in varieties])
        if varieties:
            self.variety_combo.set(varieties[0]['name'])
    
    def save(self):
        """Создает партию"""
        try:
            variety_name = self.variety_combo.get()
            sow_datetime = self.sow_datetime.get().strip()
            notes = self.notes_entry.get("1.0", "end").strip()
            
            if not variety_name:
                messagebox.showerror("Ошибка", "Выберите сорт")
                return
            
            # Находим ID сорта
            varieties = self.db.get_all_varieties()
            variety = next((v for v in varieties if v['name'] == variety_name), None)
            
            if not variety:
                messagebox.showerror("Ошибка", "Сорт не найден")
                return
            
            self.db.add_lot(variety['id'], sow_datetime, notes if notes else None)
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", "Партия создана")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось создать партию:\n{str(e)}")


class LotStatusDialog(ctk.CTkToplevel):
    """Диалог изменения статуса партии"""
    
    def __init__(self, parent, db: Database, refresh_callback, lot):
        super().__init__(parent)
        self.db = db
        self.refresh_callback = refresh_callback
        self.lot = lot
        
        self.title(f"Изменить статус: {lot['lot_code']}")
        self.geometry("400x350")
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Текущий статус
        current_status = Lot.STATUS_LABELS.get(self.lot['status'], self.lot['status'])
        ctk.CTkLabel(self, text=f"Текущий статус: {current_status}").pack(pady=10)
        
        # Новый статус
        ctk.CTkLabel(self, text="Новый статус:").pack(pady=5)
        self.status_combo = ctk.CTkComboBox(
            self,
            values=list(Lot.STATUS_LABELS.values()),
            width=250
        )
        self.status_combo.pack(pady=5)
        self.status_combo.set(current_status)
        
        # Дата (для сбора/продажи)
        ctk.CTkLabel(self, text="Дата (для сбора/продажи):").pack(pady=5)
        self.datetime_entry = ctk.CTkEntry(self, width=250)
        self.datetime_entry.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.datetime_entry.pack(pady=5)
        
        # Причина списания (если списание)
        ctk.CTkLabel(self, text="Причина списания:").pack(pady=5)
        self.reason_combo = ctk.CTkComboBox(self, width=250)
        self.reason_combo.pack(pady=5)
        
        reasons = self.db.get_all_writeoff_reasons()
        self.reason_combo.configure(values=[r['reason'] for r in reasons])
        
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
    
    def save(self):
        """Сохраняет новый статус"""
        try:
            new_status_label = self.status_combo.get()
            status_map = {v: k for k, v in Lot.STATUS_LABELS.items()}
            new_status = status_map.get(new_status_label)
            
            datetime_str = self.datetime_entry.get().strip()
            
            if new_status == "written_off":
                reason = self.reason_combo.get()
                if not reason:
                    messagebox.showerror("Ошибка", "Укажите причину списания")
                    return
                self.db.writeoff_lot(self.lot['id'], reason)
            else:
                self.db.update_lot_status(self.lot['id'], new_status, datetime_str)
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", "Статус обновлен")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось обновить статус:\n{str(e)}")


class LotFinanceDialog(ctk.CTkToplevel):
    """Диалог редактирования финансов партии"""
    
    def __init__(self, parent, db: Database, refresh_callback, lot):
        super().__init__(parent)
        self.db = db
        self.refresh_callback = refresh_callback
        self.lot = lot
        
        self.title(f"Финансы: {lot['lot_code']}")
        self.geometry("500x400")
        
        self.create_widgets()
        self.fill_fields()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Дополнительные расходы
        ctk.CTkLabel(self, text="Доп. расходы (₽):").pack(pady=5)
        self.extra_cost_entry = ctk.CTkEntry(self, width=300)
        self.extra_cost_entry.pack(pady=5)
        
        # Цена продажи
        ctk.CTkLabel(self, text="Цена продажи (₽):").pack(pady=5)
        self.sale_price_entry = ctk.CTkEntry(self, width=300)
        self.sale_price_entry.pack(pady=5)
        
        # Покупатель
        ctk.CTkLabel(self, text="Покупатель:").pack(pady=5)
        self.buyer_combo = ctk.CTkComboBox(self, width=300)
        self.buyer_combo.pack(pady=5)
        
        # Загружаем покупателей
        buyers = self.db.get_all_buyers()
        self.buyer_combo.configure(values=[b['name'] for b in buyers])
        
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
    
    def fill_fields(self):
        """Заполняет поля данными"""
        if self.lot['extra_cost']:
            self.extra_cost_entry.insert(0, str(self.lot['extra_cost']))
        if self.lot.get('sale_price') is not None:
            self.sale_price_entry.insert(0, str(self.lot['sale_price']))
        else:
            v = self.db.get_variety_by_id(self.lot['variety_id'])
            if v:
                dsp = float(v.get('default_sale_price') or 0)
                if dsp > 0:
                    self.sale_price_entry.insert(0, str(dsp))
        if self.lot.get('buyer_name'):
            self.buyer_combo.set(self.lot['buyer_name'])
    
    def save(self):
        """Сохраняет финансовые данные"""
        try:
            extra_cost = float(self.extra_cost_entry.get()) if self.extra_cost_entry.get() else None
            sale_price = float(self.sale_price_entry.get()) if self.sale_price_entry.get() else None
            buyer_name = self.buyer_combo.get() if self.buyer_combo.get() else None
            
            self.db.update_lot_finances(
                self.lot['id'],
                extra_cost=extra_cost,
                sale_price=sale_price,
                buyer_name=buyer_name
            )
            
            self.refresh_callback()
            self.destroy()
            messagebox.showinfo("Успешно", "Финансы обновлены")
            
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат числовых данных")
