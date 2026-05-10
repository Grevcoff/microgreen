import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from database import Database


class WriteoffDialog(ctk.CTkToplevel):
    """Диалог списания лотка"""
    
    def __init__(self, parent, db: Database, lot, refresh_callback):
        super().__init__(parent)
        self.db = db
        self.lot = lot
        self.refresh_callback = refresh_callback
        
        self.title(f"Списание лотка {lot['lot_code']}")
        self.geometry("400x300")
        
        self.create_widgets()
        
        # Делаем окно модальным (поверх главного)
        self.grab_set()
    
    def create_widgets(self):
        """Создает виджеты диалога"""
        # Информация
        info_label = ctk.CTkLabel(
            self,
            text=f"Списание лотка {self.lot['lot_code']}",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        info_label.pack(pady=20)
        
        # Причина списания
        ctk.CTkLabel(self, text="Причина списания:", font=ctk.CTkFont(size=14)).pack(pady=10)
        
        reasons = self.db.get_all_writeoff_reasons()
        self.reason_combo = ctk.CTkComboBox(
            self,
            values=[r['reason'] for r in reasons],
            width=300
        )
        self.reason_combo.pack(pady=10)
        
        # Заметки
        ctk.CTkLabel(self, text="Заметки (опционально):", font=ctk.CTkFont(size=14)).pack(pady=10)
        self.notes_entry = ctk.CTkEntry(self, width=300)
        self.notes_entry.pack(pady=10)
        
        # Кнопки
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        confirm_btn = ctk.CTkButton(
            btn_frame,
            text="Подтвердить списание",
            command=self.confirm_writeoff,
            width=150,
            height=40,
            fg_color="#F44336"
        )
        confirm_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Отмена",
            command=self.destroy,
            width=150,
            height=40
        )
        cancel_btn.pack(side="left", padx=10)
    
    def confirm_writeoff(self):
        """Подтверждает списание"""
        reason = self.reason_combo.get()
        notes = self.notes_entry.get().strip()
        
        if not reason:
            messagebox.showerror("Ошибка", "Выберите причину списания")
            return
        
        if messagebox.askyesno("Подтверждение", f"Списать лоток {self.lot['lot_code']}?"):
            try:
                self.db.writeoff_lot(self.lot['id'], reason)
                
                # Добавляем заметки если есть
                if notes:
                    cursor = self.db.conn.cursor()
                    cursor.execute("UPDATE lots SET notes = ? WHERE id = ?", (notes, self.lot['id']))
                    self.db.conn.commit()
                
                self.refresh_callback()
                self.destroy()
                messagebox.showinfo("Успешно", "Лоток списан")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось списать лоток:\n{str(e)}")
