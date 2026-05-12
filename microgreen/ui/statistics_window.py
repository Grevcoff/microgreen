import customtkinter as ctk
from database import Database
from utils.export import DataExporter


class StatisticsWindow(ctk.CTkFrame):
    """Окно статистики и отчетов"""
    
    def __init__(self, master, db: Database):
        super().__init__(master)
        self.db = db
        
        self.pack(fill="both", expand=True)
        self.create_ui()
        self.load_statistics()
    
    def create_ui(self):
        """Создает интерфейс"""
        # Заголовок
        title = ctk.CTkLabel(
            self,
            text="Статистика и отчеты",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=20)
        
        # Кнопки экспорта
        export_frame = ctk.CTkFrame(self)
        export_frame.pack(pady=20, padx=20, fill="x")
        
        export_title = ctk.CTkLabel(
            export_frame,
            text="Экспорт данных",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        export_title.pack(pady=10)
        
        btn_frame = ctk.CTkFrame(export_frame, fg_color="transparent")
        btn_frame.pack(pady=10)
        
        ctk.CTkButton(
            btn_frame,
            text="Экспорт сортов",
            command=self.export_varieties,
            width=200,
            height=40
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="Экспорт партий",
            command=self.export_lots,
            width=200,
            height=40
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="Экспорт покупателей",
            command=self.export_buyers,
            width=200,
            height=40
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="Финансовый отчет",
            command=self.export_financial_report,
            width=200,
            height=40,
            fg_color="green"
        ).pack(side="left", padx=5)
        
        # Статистика
        self.stats_frame = ctk.CTkFrame(self)
        self.stats_frame.pack(pady=20, padx=20, fill="both", expand=True)
    
    def load_statistics(self):
        """Загружает статистику"""
        # Очищаем
        for widget in self.stats_frame.winfo_children():
            widget.destroy()
        
        stats = self.db.get_statistics()
        lots = self.db.get_all_lots()
        varieties = self.db.get_all_varieties()
        buyers = self.db.get_all_buyers()
        
        # Общая статистика
        general_frame = ctk.CTkFrame(self.stats_frame)
        general_frame.pack(pady=10, fill="x")
        
        ctk.CTkLabel(
            general_frame,
            text="Общая статистика",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=10)
        
        # Статистика по статусам
        status_frame = ctk.CTkFrame(self.stats_frame)
        status_frame.pack(pady=10, fill="x")
        
        ctk.CTkLabel(
            status_frame,
            text="Партии по статусам",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=10)
        
        by_status = stats.get('by_status', {})
        from models import Lot
        
        for status, count in by_status.items():
            status_label = Lot.STATUS_LABELS.get(status, status)
            row = ctk.CTkFrame(status_frame)
            row.pack(fill="x", pady=2, padx=20)
            
            ctk.CTkLabel(row, text=status_label, width=200, anchor="w").pack(side="left", padx=10)
            ctk.CTkLabel(row, text=str(count), font=ctk.CTkFont(size=16, weight="bold")).pack(side="right", padx=10)
        
        # Финансовая статистика
        if stats.get('financial'):
            financial = stats['financial']
            if financial.get('total_revenue'):
                fin_frame = ctk.CTkFrame(self.stats_frame)
                fin_frame.pack(pady=10, fill="x")
                
                ctk.CTkLabel(
                    fin_frame,
                    text="Финансы (проданные партии)",
                    font=ctk.CTkFont(size=18, weight="bold")
                ).pack(pady=10)
                
                self.create_fin_row(fin_frame, "Всего партий продано", str(financial.get('total_lots', 0)))
                self.create_fin_row(fin_frame, "Общая выручка", f"{financial.get('total_revenue', 0):.2f} ₽")
                self.create_fin_row(fin_frame, "Общая себестоимость", f"{financial.get('total_cost', 0):.2f} ₽")
                
                profit = financial.get('total_profit', 0)
                color = "green" if profit > 0 else "red"
                self.create_fin_row(fin_frame, "Общая прибыль", f"{profit:.2f} ₽", color)
                
                if financial.get('avg_margin'):
                    self.create_fin_row(fin_frame, "Средняя маржа", f"{financial['avg_margin']:.1f}%")
        
        # Топ сортов по количеству партий
        top_varieties_frame = ctk.CTkFrame(self.stats_frame)
        top_varieties_frame.pack(pady=10, fill="x")
        
        ctk.CTkLabel(
            top_varieties_frame,
            text="Топ сортов по количеству партий",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=10)
        
        # Подсчет партий по сортам
        variety_counts = {}
        for lot in lots:
            var_name = lot.get('variety_name', 'Неизвестный')
            variety_counts[var_name] = variety_counts.get(var_name, 0) + 1
        
        # Сортировка
        sorted_varieties = sorted(variety_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        for var_name, count in sorted_varieties:
            row = ctk.CTkFrame(top_varieties_frame)
            row.pack(fill="x", pady=2, padx=20)
            
            ctk.CTkLabel(row, text=var_name, width=300, anchor="w").pack(side="left", padx=10)
            ctk.CTkLabel(row, text=str(count), font=ctk.CTkFont(size=16, weight="bold")).pack(side="right", padx=10)
    
    def create_fin_row(self, parent, label, value, color="white"):
        """Создает строку финансовой статистики"""
        row = ctk.CTkFrame(parent)
        row.pack(fill="x", pady=2, padx=20)
        
        ctk.CTkLabel(row, text=label, width=300, anchor="w").pack(side="left", padx=10)
        ctk.CTkLabel(row, text=value, font=ctk.CTkFont(size=16, weight="bold"), text_color=color).pack(side="right", padx=10)
    
    def export_varieties(self):
        """Экспортирует сорта"""
        try:
            varieties = self.db.get_all_varieties()
            exporter = DataExporter()
            path = exporter.export_varieties(varieties)
            self.show_export_success(path)
        except Exception as e:
            self.show_export_error(str(e))
    
    def export_lots(self):
        """Экспортирует партии"""
        try:
            lots = self.db.get_all_lots()
            exporter = DataExporter()
            path = exporter.export_lots(lots)
            self.show_export_success(path)
        except Exception as e:
            self.show_export_error(str(e))
    
    def export_buyers(self):
        """Экспортирует покупателей"""
        try:
            buyers = self.db.get_all_buyers()
            exporter = DataExporter()
            path = exporter.export_buyers(buyers)
            self.show_export_success(path)
        except Exception as e:
            self.show_export_error(str(e))
    
    def export_financial_report(self):
        """Экспортирует финансовый отчет"""
        try:
            lots = self.db.get_all_lots()
            exporter = DataExporter()
            path = exporter.export_financial_report(lots)
            if path:
                self.show_export_success(path)
            else:
                from tkinter import messagebox
                messagebox.showinfo("Информация", "Нет проданных партий для отчета")
        except Exception as e:
            self.show_export_error(str(e))
    
    def show_export_success(self, path):
        """Показывает сообщение об успешном экспорте"""
        from tkinter import messagebox
        messagebox.showinfo("Успешно", f"Данные экспортированы:\n{path}")
    
    def show_export_error(self, error):
        """Показывает сообщение об ошибке экспорта"""
        from tkinter import messagebox
        messagebox.showerror("Ошибка", f"Не удалось экспортировать данные:\n{error}")
