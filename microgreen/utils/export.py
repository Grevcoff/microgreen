import pandas as pd
from typing import List, Dict
import os


class DataExporter:
    """Класс для экспорта данных в Excel"""
    
    @staticmethod
    def export_varieties(varieties: List[Dict], filename: str = "varieties_export.xlsx"):
        """Экспортирует сорта в Excel"""
        df = pd.DataFrame(varieties)
        
        # Удаляем колонку id при экспорте
        if 'id' in df.columns:
            df = df.drop('id', axis=1)
        
        # Переименовываем колонки для читаемости
        column_names = {
            'name': 'Название',
            'seeds_per_lot': 'Семян на лоток (г)',
            'seed_cost_per_gram': 'Цена за грамм (₽)',
            'growing_days': 'Дней для выращивания',
            'base_cost': 'Баз. стоимость (₽)',
            'default_sale_price': 'Цена продажи за лоток (шаблон) (₽)',
            'harvest_height_cm': 'Высота сбора (см)',
            'created_at': 'Создан'
        }
        df = df.rename(columns=column_names)
        
        filepath = os.path.join("exports", filename)
        os.makedirs("exports", exist_ok=True)
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        return filepath
    
    @staticmethod
    def export_lots(lots: List[Dict], filename: str = "lots_export.xlsx"):
        """Экспортирует партии в Excel"""
        df = pd.DataFrame(lots)
        
        # Выбираем нужные колонки
        columns_to_export = [
            'lot_code', 'variety_name', 'sow_datetime', 'harvest_datetime',
            'sale_datetime', 'status', 'base_cost', 'extra_cost', 'total_cost',
            'sale_price', 'profit', 'margin_percent', 'buyer_name', 'notes'
        ]
        
        # Фильтруем только существующие колонки
        existing_columns = [col for col in columns_to_export if col in df.columns]
        df = df[existing_columns]
        
        # Переименовываем колонки
        column_names = {
            'lot_code': 'Код партии',
            'variety_name': 'Сорт',
            'sow_datetime': 'Дата посева',
            'harvest_datetime': 'Дата сбора',
            'sale_datetime': 'Дата продажи',
            'status': 'Статус',
            'base_cost': 'Баз. стоимость (₽)',
            'extra_cost': 'Доп. расходы (₽)',
            'total_cost': 'Итого стоимость (₽)',
            'sale_price': 'Цена продажи (₽)',
            'profit': 'Прибыль (₽)',
            'margin_percent': 'Маржа (%)',
            'buyer_name': 'Покупатель',
            'notes': 'Заметки'
        }
        df = df.rename(columns=column_names)
        
        filepath = os.path.join("exports", filename)
        os.makedirs("exports", exist_ok=True)
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        return filepath
    
    @staticmethod
    def export_buyers(buyers: List[Dict], filename: str = "buyers_export.xlsx"):
        """Экспортирует покупателей в Excel"""
        df = pd.DataFrame(buyers)
        
        if 'id' in df.columns:
            df = df.drop('id', axis=1)
        
        column_names = {
            'name': 'Название',
            'contact': 'Контакт',
            'is_wholesale': 'Тип'
        }
        df = df.rename(columns=column_names)
        
        # Заменяем boolean на текст
        if 'Тип' in df.columns:
            df['Тип'] = df['Тип'].apply(lambda x: 'Опт' if x else 'Розница')
        
        filepath = os.path.join("exports", filename)
        os.makedirs("exports", exist_ok=True)
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        return filepath
    
    @staticmethod
    def export_financial_report(lots: List[Dict], filename: str = "financial_report.xlsx"):
        """Экспортирует финансовый отчет"""
        # Фильтруем только проданные партии
        sold_lots = [lot for lot in lots if lot.get('status') == 'sold']
        
        if not sold_lots:
            return None
        
        df = pd.DataFrame(sold_lots)
        
        columns = ['lot_code', 'variety_name', 'sow_datetime', 'sale_datetime',
                  'total_cost', 'sale_price', 'profit', 'margin_percent', 'buyer_name']
        existing_columns = [col for col in columns if col in df.columns]
        df = df[existing_columns]
        
        column_names = {
            'lot_code': 'Код партии',
            'variety_name': 'Сорт',
            'sow_datetime': 'Дата посева',
            'sale_datetime': 'Дата продажи',
            'total_cost': 'Себестоимость (₽)',
            'sale_price': 'Выручка (₽)',
            'profit': 'Прибыль (₽)',
            'margin_percent': 'Маржа (%)',
            'buyer_name': 'Покупатель'
        }
        df = df.rename(columns=column_names)
        
        # Добавляем итоговую строку
        summary_row = {
            'Код партии': 'ИТОГО',
            'Себестоимость (₽)': df['Себестоимость (₽)'].sum(),
            'Выручка (₽)': df['Выручка (₽)'].sum(),
            'Прибыль (₽)': df['Прибыль (₽)'].sum(),
            'Маржа (%)': df['Маржа (%)'].mean()
        }
        df = pd.concat([df, pd.DataFrame([summary_row])], ignore_index=True)
        
        filepath = os.path.join("exports", filename)
        os.makedirs("exports", exist_ok=True)
        
        df.to_excel(filepath, index=False, engine='openpyxl')
        return filepath
