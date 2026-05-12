from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Variety:
    """Модель сорта микрозелени"""
    id: int
    name: str
    seeds_per_lot: float
    seed_cost_per_gram: float
    growing_days: int = 0
    base_cost: float = 0.0
    default_sale_price: float = 0.0
    harvest_height_cm: Optional[float] = None
    created_at: Optional[str] = None
    
    @property
    def total_days(self) -> int:
        """Общее количество дней выращивания"""
        return self.growing_days
    
    @property
    def seed_cost_per_lot(self) -> float:
        """Стоимость семян на один лоток"""
        return self.seeds_per_lot * self.seed_cost_per_gram


@dataclass
class Lot:
    """Модель партии микрозелени"""
    id: Optional[int] = None
    lot_code: str = ""
    variety_id: int = 0
    variety_name: str = ""
    sow_datetime: str = ""
    harvest_datetime: Optional[str] = None
    sale_datetime: Optional[str] = None
    status: str = "seeded"
    base_cost: float = 0.0
    extra_cost: float = 0.0
    total_cost: float = 0.0
    sale_price: Optional[float] = None
    profit: Optional[float] = None
    margin_percent: Optional[float] = None
    buyer_name: Optional[str] = None
    writeoff_reason: Optional[str] = None
    notes: Optional[str] = None
    change_log: Optional[str] = None
    
    @property
    def days_since_sow(self) -> int:
        """Дней с момента посева"""
        if not self.sow_datetime:
            return 0
        sow_date = datetime.strptime(self.sow_datetime, "%Y-%m-%d %H:%M:%S")
        return (datetime.now() - sow_date).days
    
    @property
    def is_profitable(self) -> bool:
        """Прибыльна ли партия"""
        return self.profit and self.profit > 0
    
    STATUSES = [
        "seeded",      # Посеяно
        "dark",        # В темноте
        "light",       # На свету
        "growing",     # Растет
        "ready",       # Готово к сбору
        "harvested",   # Собрано
        "sold",        # Продано
        "written_off"  # Списано
    ]
    
    STATUS_LABELS = {
        "seeded": "Посеяно",
        "dark": "В темноте",
        "light": "На свету",
        "growing": "Растет",
        "ready": "Готово",
        "harvested": "Собрано",
        "sold": "Продано",
        "written_off": "Списано"
    }


@dataclass
class Buyer:
    """Модель покупателя"""
    id: Optional[int] = None
    name: str = ""
    contact: Optional[str] = None
    is_wholesale: bool = False
    
    @property
    def type_label(self) -> str:
        """Тип покупателя"""
        return "Опт" if self.is_wholesale else "Розница"


@dataclass
class WriteoffReason:
    """Модель причины списания"""
    id: int
    reason: str
