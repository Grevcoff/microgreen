import customtkinter as ctk
from tkinter import messagebox, filedialog
from datetime import datetime, timedelta
from database import Database
from models import Lot


class ReportsWindow(ctk.CTkFrame):
    """Окно отчетов с 3 вкладками (ОКНО 5)"""
    
    def __init__(self, master, db: Database):
        super().__init__(master)
        self.db = db
        
        self.pack(fill="both", expand=True)
        self.create_widgets()
    
    def create_widgets(self):
        """Создает виджеты"""
        # Заголовок
        title = ctk.CTkLabel(
            self,
            text="Отчеты",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=20)
        
        # Вкладки
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.tabview.add("Текущие остатки")
        self.tabview.add("Финансы за период")
        self.tabview.add("Аналитика по культурам")
        
        # Содержимое вкладок
        self.create_inventory_tab()
        self.create_finance_tab()
        self.create_analytics_tab()
    
    def create_inventory_tab(self):
        """Создает вкладку текущих остатков"""
        tab = self.tabview.tab("Текущие остатки")
        
        # Кнопки экспорта
        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.pack(pady=10, fill="x")
        
        ctk.CTkButton(btn_frame, text="📄 Экспорт TXT", command=self.export_inventory_txt,
                     width=150, height=40).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="📊 Экспорт CSV", command=self.export_inventory_csv,
                     width=150, height=40).pack(side="left", padx=5)
        
        # Таблица остатков
        self.inventory_frame = ctk.CTkScrollableFrame(tab)
        self.inventory_frame.pack(fill="both", expand=True, pady=10)
        
        self.load_inventory()
    
    def load_inventory(self):
        """Загружает текущие остатки"""
        # Очищаем
        for widget in self.inventory_frame.winfo_children():
            widget.destroy()
        
        # Получаем готовые лотки
        lots = self.db.get_all_lots()
        ready_lots = [l for l in lots if l['status'] in ['ready', 'harvested']]
        
        if not ready_lots:
            ctk.CTkLabel(self.inventory_frame, text="Нет готовых лотков").pack(pady=20)
            return
        
        # Группируем по культурам
        by_variety = {}
        for lot in ready_lots:
            var_name = lot.get('variety_name', 'Неизвестно')
            if var_name not in by_variety:
                by_variety[var_name] = []
            by_variety[var_name].append(lot)
        
        # Отображаем
        for var_name, lots_list in by_variety.items():
            variety_frame = ctk.CTkFrame(self.inventory_frame)
            variety_frame.pack(fill="x", pady=5)
            
            ctk.CTkLabel(variety_frame, text=var_name, font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
            
            for lot in lots_list:
                lot_frame = ctk.CTkFrame(variety_frame)
                lot_frame.pack(fill="x", padx=20, pady=2)
                
                cost = f"{lot['total_cost']:.2f} ₽" if lot['total_cost'] else '-'
                price = f"{lot['sale_price']:.2f} ₽" if lot['sale_price'] else '-'
                
                text = f"{lot['lot_code']} | Посев: {lot['sow_datetime'][:10]} | Себестоимость: {cost} | Цена: {price}"
                ctk.CTkLabel(lot_frame, text=text).pack(pady=3)
    
    def export_inventory_txt(self):
        """Экспортирует остатки в TXT"""
        lots = self.db.get_all_lots()
        ready_lots = [l for l in lots if l['status'] in ['ready', 'harvested']]
        
        if not ready_lots:
            messagebox.showinfo("Информация", "Нет готовых лотков для экспорта")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        
        if not filepath:
            return
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=== ОТЧЕТ ПО ГОТОВЫМ ЛОТКАМ ===\n")
                f.write(f"Дата: {datetime.now().strftime('%d.%m.%Y')}\n\n")
                
                by_variety = {}
                for lot in ready_lots:
                    var_name = lot.get('variety_name', 'Неизвестно')
                    if var_name not in by_variety:
                        by_variety[var_name] = []
                    by_variety[var_name].append(lot)
                
                total_cost = 0
                total_count = 0
                
                for var_name, lots_list in by_variety.items():
                    f.write(f"{var_name}:\n")
                    for lot in lots_list:
                        cost = lot['total_cost'] or 0
                        price = lot['sale_price'] or 0
                        f.write(f"  - {lot['lot_code']} | Посев: {lot['sow_datetime'][:10]} | Себестоимость: {cost:.0f}₽ | Цена: {price:.0f}₽\n")
                        total_cost += price
                        total_count += 1
                    f.write("\n")
                
                f.write(f"ИТОГО: {total_count} лотка | Общая стоимость: {total_cost:.0f}₽\n")
            
            messagebox.showinfo("Успешно", f"Отчет сохранен:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить отчет:\n{str(e)}")
    
    def export_inventory_csv(self):
        """Экспортирует остатки в CSV"""
        from utils.export import DataExporter
        lots = self.db.get_all_lots()
        ready_lots = [l for l in lots if l['status'] in ['ready', 'harvested']]
        
        if not ready_lots:
            messagebox.showinfo("Информация", "Нет готовых лотков для экспорта")
            return
        
        try:
            exporter = DataExporter()
            path = exporter.export_lots(ready_lots, "inventory_export.xlsx")
            messagebox.showinfo("Успешно", f"Отчет сохранен:\n{path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не сохранить отчет:\n{str(e)}")
    
    def create_finance_tab(self):
        """Создает вкладку финансов за период"""
        tab = self.tabview.tab("Финансы за период")
        
        # Выбор периода
        period_frame = ctk.CTkFrame(tab, fg_color="transparent")
        period_frame.pack(pady=10, fill="x")
        
        ctk.CTkLabel(period_frame, text="От:").pack(side="left", padx=5)
        self.date_from = ctk.CTkEntry(period_frame, width=120)
        self.date_from.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
        self.date_from.pack(side="left", padx=5)
        
        ctk.CTkLabel(period_frame, text="До:").pack(side="left", padx=5)
        self.date_to = ctk.CTkEntry(period_frame, width=120)
        self.date_to.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_to.pack(side="left", padx=5)
        
        ctk.CTkButton(period_frame, text="Применить", command=self.load_finance_data,
                     width=100).pack(side="left", padx=5)
        
        ctk.CTkButton(period_frame, text="Экспорт CSV", command=self.export_finance_csv,
                     width=120).pack(side="right", padx=5)
        
        # Статистика
        self.finance_stats_frame = ctk.CTkFrame(tab)
        self.finance_stats_frame.pack(pady=10, fill="x")
        
        # График (таблица для простоты)
        self.finance_chart_frame = ctk.CTkScrollableFrame(tab)
        self.finance_chart_frame.pack(fill="both", expand=True, pady=10)
        
        self.load_finance_data()
    
    def load_finance_data(self):
        """Загружает финансовые данные за период"""
        # Очищаем
        for widget in self.finance_stats_frame.winfo_children():
            widget.destroy()
        for widget in self.finance_chart_frame.winfo_children():
            widget.destroy()
        
        try:
            date_from = self.date_from.get()
            date_to = self.date_to.get()
        except:
            return
        
        # Получаем проданные лотки за период
        lots = self.db.get_all_lots()
        sold_lots = []
        for lot in lots:
            if lot['status'] == 'sold' and lot['sale_datetime']:
                sale_date = lot['sale_datetime'][:10]
                if date_from <= sale_date <= date_to:
                    sold_lots.append(lot)
        
        # Статистика
        total_revenue = sum(l['sale_price'] or 0 for l in sold_lots)
        total_cost = sum(l['total_cost'] or 0 for l in sold_lots)
        total_profit = sum(l['profit'] or 0 for l in sold_lots)
        avg_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
        
        # Списанные
        written_off = [l for l in lots if l['status'] == 'written_off']
        written_off_count = len([l for l in written_off if l['harvest_datetime'] and date_from <= l['harvest_datetime'][:10] <= date_to])
        
        # Отображаем статистику
        stats = [
            ("Выручка", f"{total_revenue:.2f} ₽"),
            ("Себестоимость", f"{total_cost:.2f} ₽"),
            ("Прибыль", f"{total_profit:.2f} ₽"),
            ("Маржа", f"{avg_margin:.1f}%"),
            ("Продано", str(len(sold_lots))),
            ("Списано", str(written_off_count))
        ]
        
        for label, value in stats:
            row = ctk.CTkFrame(self.finance_stats_frame)
            row.pack(fill="x", pady=2, padx=20)
            ctk.CTkLabel(row, text=label, width=150, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=value, font=ctk.CTkFont(weight="bold")).pack(side="right")
        
        # График по дням (упрощенно - таблица)
        header = ctk.CTkFrame(self.finance_chart_frame)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="Дата", width=100).pack(side="left")
        ctk.CTkLabel(header, text="Прибыль", width=100).pack(side="left")
        
        # Группируем по датам
        by_date = {}
        for lot in sold_lots:
            date = lot['sale_datetime'][:10]
            if date not in by_date:
                by_date[date] = 0
            by_date[date] += lot['profit'] or 0
        
        for date, profit in sorted(by_date.items()):
            row = ctk.CTkFrame(self.finance_chart_frame)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=date, width=100).pack(side="left")
            ctk.CTkLabel(row, text=f"{profit:.2f} ₽", width=100).pack(side="left")
    
    def export_finance_csv(self):
        """Экспортирует финансовый отчет в CSV"""
        from utils.export import DataExporter
        lots = self.db.get_all_lots()
        try:
            exporter = DataExporter()
            path = exporter.export_financial_report(lots)
            if path:
                messagebox.showinfo("Успешно", f"Отчет сохранен:\n{path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить отчет:\n{str(e)}")
    
    def create_analytics_tab(self):
        """Создает вкладку аналитики по культурам"""
        tab = self.tabview.tab("Аналитика по культурам")
        
        # Таблица
        self.analytics_frame = ctk.CTkScrollableFrame(tab)
        self.analytics_frame.pack(fill="both", expand=True, pady=10)
        
        self.load_analytics()
    
    def load_analytics(self):
        """Загружает аналитику по культурам"""
        # Очищаем
        for widget in self.analytics_frame.winfo_children():
            widget.destroy()
        
        lots = self.db.get_all_lots()
        varieties = self.db.get_all_varieties()
        
        # Заголовок
        header = ctk.CTkFrame(self.analytics_frame)
        header.pack(fill="x")
        headers = ["Культура", "Всего", "Продано", "Списано", "% списаний", "Средняя прибыль"]
        for h in headers:
            ctk.CTkLabel(header, text=h, width=120, font=ctk.CTkFont(weight="bold")).pack(side="left")
        
        # Данные по культурам
        analytics = []
        for variety in varieties:
            var_lots = [l for l in lots if l['variety_id'] == variety['id']]
            total = len(var_lots)
            sold = len([l for l in var_lots if l['status'] == 'sold'])
            written_off = len([l for l in var_lots if l['status'] == 'written_off'])
            writeoff_percent = (written_off / total * 100) if total > 0 else 0
            
            sold_lots = [l for l in var_lots if l['status'] == 'sold']
            avg_profit = sum(l['profit'] or 0 for l in sold_lots) / len(sold_lots) if sold_lots else 0
            
            analytics.append({
                'name': variety['name'],
                'total': total,
                'sold': sold,
                'written_off': written_off,
                'writeoff_percent': writeoff_percent,
                'avg_profit': avg_profit
            })
        
        # Сортировка по прибыльности
        analytics.sort(key=lambda x: x['avg_profit'], reverse=True)
        
        # Отображаем
        for a in analytics:
            row = ctk.CTkFrame(self.analytics_frame)
            row.pack(fill="x", pady=2)
            
            values = [
                a['name'],
                str(a['total']),
                str(a['sold']),
                str(a['written_off']),
                f"{a['writeoff_percent']:.1f}%",
                f"{a['avg_profit']:.2f} ₽"
            ]
            
            for v in values:
                ctk.CTkLabel(row, text=v, width=120).pack(side="left")
