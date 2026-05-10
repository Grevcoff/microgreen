from PIL import Image, ImageDraw, ImageFont
from typing import Dict
import os


class LabelGenerator:
    """Генератор этикеток для партий микрозелени"""
    
    @staticmethod
    def generate_lot_label(lot: Dict, variety: Dict, output_path: str = None) -> str:
        """Генерирует этикетку для партии"""
        
        # Размеры этикетки (в пикселях, 300 DPI для печати)
        width, height = 600, 400
        
        # Создаем изображение
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Пытаемся использовать системный шрифт, иначе используем стандартный
        try:
            title_font = ImageFont.truetype("arial.ttf", 36)
            text_font = ImageFont.truetype("arial.ttf", 20)
            small_font = ImageFont.truetype("arial.ttf", 16)
        except:
            title_font = ImageFont.load_default()
            text_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Заголовок
        title = "МИКРОЗЕЛЕНЬ"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((width - title_width) // 2, 20), title, fill='darkgreen', font=title_font)
        
        # Код партии
        lot_code = lot.get('lot_code', '')
        code_bbox = draw.textbbox((0, 0), lot_code, font=text_font)
        code_width = code_bbox[2] - code_bbox[0]
        draw.text(((width - code_width) // 2, 80), lot_code, fill='black', font=text_font)
        
        # Сорт
        variety_name = variety.get('name', '')
        name_bbox = draw.textbbox((0, 0), variety_name, font=title_font)
        name_width = name_bbox[2] - name_bbox[0]
        draw.text(((width - name_width) // 2, 130), variety_name, fill='darkgreen', font=title_font)
        
        # Дата посева
        sow_date = lot.get('sow_datetime', '')[:10]  # Только дата
        draw.text((30, 200), f"Посев: {sow_date}", fill='black', font=text_font)
        
        # Дата сбора (если есть)
        harvest_date = lot.get('harvest_datetime', '')
        if harvest_date:
            harvest_date = harvest_date[:10]
            draw.text((30, 240), f"Сбор: {harvest_date}", fill='black', font=text_font)
        else:
            # Расчетная дата сбора
            total_days = variety.get('growing_days', 0)
            draw.text((30, 240), f"Готовность через {total_days} дней", fill='gray', font=text_font)
        
        # Высота сбора
        harvest_height = variety.get('harvest_height_cm')
        if harvest_height:
            draw.text((30, 280), f"Высота: {harvest_height} см", fill='black', font=text_font)
        
        # Внизу - информация о хранении
        storage_text = "Хранить при 2-4°C"
        storage_bbox = draw.textbbox((0, 0), storage_text, font=small_font)
        storage_width = storage_bbox[2] - storage_bbox[0]
        draw.text(((width - storage_width) // 2, 360), storage_text, fill='gray', font=small_font)
        
        # Сохраняем изображение
        if output_path is None:
            os.makedirs("labels", exist_ok=True)
            output_path = os.path.join("labels", f"{lot_code}.png")
        
        img.save(output_path, 'PNG', dpi=(300, 300))
        return output_path
    
    @staticmethod
    def generate_price_label(variety_name: str, price: float, output_path: str = None) -> str:
        """Генерирует ценник"""
        
        width, height = 300, 200
        
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        try:
            title_font = ImageFont.truetype("arial.ttf", 28)
            price_font = ImageFont.truetype("arial.ttf", 40)
        except:
            title_font = ImageFont.load_default()
            price_font = ImageFont.load_default()
        
        # Название
        name_bbox = draw.textbbox((0, 0), variety_name, font=title_font)
        name_width = name_bbox[2] - name_bbox[0]
        draw.text(((width - name_width) // 2, 20), variety_name, fill='black', font=title_font)
        
        # Цена
        price_text = f"{price:.2f} ₽"
        price_bbox = draw.textbbox((0, 0), price_text, font=price_font)
        price_width = price_bbox[2] - price_bbox[0]
        draw.text(((width - price_width) // 2, 80), price_text, fill='red', font=price_font)
        
        # Надпись "за лоток"
        per_lot_text = "за лоток"
        per_lot_bbox = draw.textbbox((0, 0), per_lot_text, font=title_font)
        per_lot_width = per_lot_bbox[2] - per_lot_bbox[0]
        draw.text(((width - per_lot_width) // 2, 140), per_lot_text, fill='gray', font=title_font)
        
        if output_path is None:
            os.makedirs("labels", exist_ok=True)
            safe_name = variety_name.replace(" ", "_").replace("/", "_")
            output_path = os.path.join("labels", f"price_{safe_name}.png")
        
        img.save(output_path, 'PNG', dpi=(300, 300))
        return output_path
