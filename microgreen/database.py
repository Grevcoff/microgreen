import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Tuple


class Database:
    """Класс для работы с базой данных SQLite"""
    
    def __init__(self, db_path: str = "microgreen.db"):
        self.db_path = db_path
        self.conn = None
        self.connect()
        self.initialize_database()
    
    def connect(self):
        """Создает подключение к базе данных"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
    
    def close(self):
        """Закрывает подключение к базе данных"""
        if self.conn:
            self.conn.close()
    
    def initialize_database(self):
        """Инициализирует структуру базы данных"""
        cursor = self.conn.cursor()
        
        # Таблица varieties
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS varieties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                seeds_per_lot REAL NOT NULL,
                seed_cost_per_gram REAL NOT NULL,
                growing_days INTEGER NOT NULL,
                base_cost REAL NOT NULL,
                default_sale_price REAL NOT NULL DEFAULT 0,
                harvest_height_cm REAL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("PRAGMA table_info(varieties)")
        variety_columns = [row[1] for row in cursor.fetchall()]
        if "default_sale_price" not in variety_columns:
            cursor.execute("""
                ALTER TABLE varieties ADD COLUMN default_sale_price REAL NOT NULL DEFAULT 0
            """)
        
        # Таблица lots
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS lots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lot_code TEXT UNIQUE NOT NULL,
                variety_id INTEGER NOT NULL,
                sow_datetime DATETIME NOT NULL,
                harvest_datetime DATETIME,
                sale_datetime DATETIME,
                status TEXT NOT NULL DEFAULT 'seeded',
                base_cost REAL NOT NULL,
                extra_cost REAL DEFAULT 0,
                total_cost REAL,
                sale_price REAL,
                profit REAL,
                margin_percent REAL,
                buyer_name TEXT,
                writeoff_reason TEXT,
                notes TEXT,
                change_log TEXT,
                FOREIGN KEY (variety_id) REFERENCES varieties(id)
            )
        """)
        
        # Таблица writeoff_reasons
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS writeoff_reasons (
                id INTEGER PRIMARY KEY,
                reason TEXT UNIQUE NOT NULL
            )
        """)
        
        # Таблица buyers
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS buyers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                contact TEXT,
                is_wholesale BOOLEAN DEFAULT 0
            )
        """)
        
        # Заполняем причины списания при первой инициализации
        cursor.execute("SELECT COUNT(*) FROM writeoff_reasons")
        if cursor.fetchone()[0] == 0:
            reasons = ["Плесень", "Низкая всхожесть", "Переросли", "Мех. повреждение", "Истек срок", "Другое"]
            for i, reason in enumerate(reasons, 1):
                cursor.execute("INSERT INTO writeoff_reasons (id, reason) VALUES (?, ?)", (i, reason))

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY NOT NULL,
                value TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                buyer_id INTEGER NOT NULL,
                notes TEXT,
                status TEXT NOT NULL DEFAULT 'draft',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (buyer_id) REFERENCES buyers(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                variety_id INTEGER NOT NULL,
                qty INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY (variety_id) REFERENCES varieties(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_line_lots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_line_id INTEGER NOT NULL,
                lot_id INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                FOREIGN KEY (order_line_id) REFERENCES order_lines(id) ON DELETE CASCADE,
                FOREIGN KEY (lot_id) REFERENCES lots(id),
                UNIQUE (lot_id)
            )
        """)
        
        self.conn.commit()
    
    # ===== BUSINESS LOGIC =====
    
    def calculate_remaining_days(self, lot: Dict) -> int:
        """Расчет оставшихся дней до сбора"""
        variety = self.get_variety_by_id(lot['variety_id'])
        if not variety:
            return 0
        
        total_days = variety['growing_days']
        sow_date = datetime.strptime(lot['sow_datetime'], "%Y-%m-%d %H:%M:%S")
        days_passed = (datetime.now() - sow_date).days
        remaining = total_days - days_passed
        return max(0, remaining)
    
    def auto_update_statuses(self):
        """Авто-смена статусов при запуске приложения"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM lots WHERE status IN ('dark', 'growing')")
        lots = [dict(row) for row in cursor.fetchall()]
        
        for lot in lots:
            variety = self.get_variety_by_id(lot['variety_id'])
            if not variety:
                continue
            
            sow_date = datetime.strptime(lot['sow_datetime'], "%Y-%m-%d %H:%M:%S")
            days_passed = (datetime.now() - sow_date).days
            
            # Логика: dark -> growing -> ready
            if days_passed < variety['growing_days']:
                if lot['status'] == 'dark':
                    new_status = 'growing'
                else:
                    new_status = lot['status']
            else:
                new_status = 'ready'
            
            if lot['status'] != new_status:
                self.update_lot_status(lot['id'], new_status)
    
    def calculate_margin(self, sale_price: float, total_cost: float) -> Tuple[float, float]:
        """Расчет прибыли и маржи"""
        if sale_price and total_cost:
            profit = sale_price - total_cost
            margin = (profit / sale_price) * 100
            return profit, margin
        return 0, 0
    
    def validate_action(self, lot: Dict, action: str) -> Tuple[bool, str]:
        """Валидация действий над лотком"""
        if action == 'sell':
            if lot['status'] in ['seeded', 'dark', 'light', 'growing']:
                return False, "Нельзя продать лоток, который еще не собран!"
            if lot['status'] in ['sold', 'written_off']:
                return False, "Этот лоток уже продан или списан!"
        
        if action == 'harvest':
            if lot['status'] in ['sold', 'written_off']:
                return False, "Нельзя собрать уже проданный или списанный лоток!"
        
        if action == 'writeoff':
            if lot['status'] in ['sold', 'written_off']:
                return False, "Этот лоток уже продан или списан!"
        
        return True, ""
    
    # ===== VARIETIES =====
    
    def add_variety(self, name: str, seeds_per_lot: float, seed_cost_per_gram: float,
                    growing_days: int, base_cost: float, default_sale_price: float,
                    harvest_height_cm: Optional[float] = None) -> int:
        """Добавляет новый сорт"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO varieties (name, seeds_per_lot, seed_cost_per_gram, growing_days,
                base_cost, default_sale_price, harvest_height_cm)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, seeds_per_lot, seed_cost_per_gram, growing_days, base_cost,
              default_sale_price, harvest_height_cm))
        self.conn.commit()
        return cursor.lastrowid
    
    def get_variety(self, variety_id: int) -> Optional[Dict]:
        """Получает сорт по ID"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM varieties WHERE id = ?", (variety_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_varieties(self) -> List[Dict]:
        """Получает все сорта"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM varieties ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]
    
    def update_variety(self, variety_id: int, **kwargs) -> bool:
        """Обновляет сорт"""
        allowed_fields = ['name', 'seeds_per_lot', 'seed_cost_per_gram', 'growing_days',
                         'base_cost', 'default_sale_price', 'harvest_height_cm']
        updates = []
        values = []
        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f"{field} = ?")
                values.append(value)
        
        if not updates:
            return False
        
        values.append(variety_id)
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE varieties SET {', '.join(updates)} WHERE id = ?", values)
        self.conn.commit()
        return cursor.rowcount > 0
    
    def delete_variety(self, variety_id: int) -> bool:
        """Удаляет сорт"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM varieties WHERE id = ?", (variety_id,))
        self.conn.commit()
        return cursor.rowcount > 0
    
    # ===== LOTS =====
    
    def generate_lot_code(self, year: Optional[int] = None) -> str:
        """Генерирует уникальный код партии: MG-YYYY-NNN (номер считается в пределах года)."""
        if year is None:
            year = datetime.now().year
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT lot_code FROM lots 
            WHERE lot_code LIKE ? 
            ORDER BY lot_code DESC 
            LIMIT 1
        """, (f"MG-{year}-%",))
        row = cursor.fetchone()
        
        if row:
            last_code = row[0]
            last_num = int(last_code.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"MG-{year}-{new_num:03d}"
    
    def add_lot(self, variety_id: int, sow_datetime: str, notes: Optional[str] = None, lot_code: Optional[str] = None) -> int:
        """Добавляет новую партию"""
        # Получаем данные сорта для расчета базовой стоимости
        variety = self.get_variety(variety_id)
        if not variety:
            raise ValueError("Variety not found")
        
        # Расчет базовой стоимости: base_cost из шаблона + стоимость семян
        seed_cost = variety['seeds_per_lot'] * variety['seed_cost_per_gram']
        base_cost = variety['base_cost'] + seed_cost
        
        # Генерируем код партии, если не предоставлен
        if not lot_code:
            year = datetime.strptime(sow_datetime, "%Y-%m-%d %H:%M:%S").year
            lot_code = self.generate_lot_code(year)
        
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO lots (lot_code, variety_id, sow_datetime, status, base_cost, total_cost, notes)
            VALUES (?, ?, ?, 'dark', ?, ?, ?)
        """, (lot_code, variety_id, sow_datetime, base_cost, base_cost, notes))
        
        lot_id = cursor.lastrowid
        
        # Добавляем запись в лог изменений
        self._log_change(lot_id, "status", None, "dark")
        self.conn.commit()
        
        return lot_id
    
    def get_lot(self, lot_id: int) -> Optional[Dict]:
        """Получает партию по ID с названием сорта"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT l.*, v.name as variety_name 
            FROM lots l
            LEFT JOIN varieties v ON l.variety_id = v.id
            WHERE l.id = ?
        """, (lot_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_lots(self, status: Optional[str] = None) -> List[Dict]:
        """Получает все партии с фильтром по статусу"""
        cursor = self.conn.cursor()
        if status:
            cursor.execute("""
                SELECT l.*, v.name as variety_name 
                FROM lots l
                LEFT JOIN varieties v ON l.variety_id = v.id
                WHERE l.status = ?
                ORDER BY l.sow_datetime DESC
            """, (status,))
        else:
            cursor.execute("""
                SELECT l.*, v.name as variety_name 
                FROM lots l
                LEFT JOIN varieties v ON l.variety_id = v.id
                ORDER BY l.sow_datetime DESC
            """)
        return [dict(row) for row in cursor.fetchall()]
    
    def update_lot_status(self, lot_id: int, new_status: str, datetime_str: Optional[str] = None) -> bool:
        """Обновляет статус партии и соответствующую дату"""
        lot = self.get_lot(lot_id)
        if not lot:
            return False
        
        old_status = lot['status']
        
        updates = ["status = ?"]
        values = [new_status]
        
        # Дату продажи и дату сбора/списания храним в разных колонках (дашборд — по sale_datetime)
        if datetime_str:
            if new_status == 'sold':
                updates.append("sale_datetime = ?")
                values.append(datetime_str)
            elif new_status in ('harvested', 'written_off'):
                updates.append("harvest_datetime = ?")
                values.append(datetime_str)
        
        values.append(lot_id)
        
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE lots SET {', '.join(updates)} WHERE id = ?", values)
        
        # Логируем изменение
        self._log_change(lot_id, "status", old_status, new_status)
        self.conn.commit()
        
        return True
    
    def advance_lot_status(self, lot_id: int) -> Tuple[bool, str]:
        """Переводит статус на следующий этап (только вперед)"""
        status_order = ['dark', 'growing', 'ready']
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT status FROM lots WHERE id = ?", (lot_id,))
        result = cursor.fetchone()
        
        if not result:
            return False, "Лоток не найден"
        
        current_status = result[0]
        
        try:
            current_index = status_order.index(current_status)
            if current_index < len(status_order) - 1:
                new_status = status_order[current_index + 1]
                self.update_lot_status(lot_id, new_status)
                return True, f"Статус изменен на {new_status}"
            else:
                return False, "Лоток уже в финальном статусе"
        except ValueError:
            return False, f"Неизвестный статус: {current_status}"
    
    def update_lot_finances(self, lot_id: int, extra_cost: Optional[float] = None,
                           sale_price: Optional[float] = None, buyer_name: Optional[str] = None) -> bool:
        """Обновляет финансовые данные партии"""
        lot = self.get_lot(lot_id)
        if not lot:
            return False
        
        updates = []
        values = []
        
        if extra_cost is not None:
            updates.append("extra_cost = ?")
            values.append(extra_cost)
        
        if sale_price is not None:
            updates.append("sale_price = ?")
            values.append(sale_price)
        
        if buyer_name is not None:
            updates.append("buyer_name = ?")
            values.append(buyer_name)
        
        if not updates:
            return False
        
        # Пересчитываем total_cost, profit, margin
        new_extra_cost = extra_cost if extra_cost is not None else lot['extra_cost']
        new_sale_price = sale_price if sale_price is not None else lot['sale_price']
        
        new_total_cost = lot['base_cost'] + new_extra_cost
        updates.append("total_cost = ?")
        values.append(new_total_cost)
        
        if new_sale_price:
            new_profit = new_sale_price - new_total_cost
            new_margin = (new_profit / new_sale_price) * 100 if new_sale_price > 0 else 0
            updates.append("profit = ?")
            updates.append("margin_percent = ?")
            values.extend([new_profit, new_margin])
        
        values.append(lot_id)
        
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE lots SET {', '.join(updates)} WHERE id = ?", values)
        self.conn.commit()
        
        return cursor.rowcount > 0
    
    def writeoff_lot(self, lot_id: int, reason: str) -> bool:
        """Списывает партию"""
        lot = self.get_lot(lot_id)
        if not lot:
            return False
        
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE lots 
            SET status = 'written_off', writeoff_reason = ?, harvest_datetime = ?
            WHERE id = ?
        """, (reason, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), lot_id))
        
        self._log_change(lot_id, "status", lot['status'], "written_off")
        self.conn.commit()
        
        return cursor.rowcount > 0
    
    def delete_lot(self, lot_id: int) -> bool:
        """Удаляет партию"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM lots WHERE id = ?", (lot_id,))
        self.conn.commit()
        return cursor.rowcount > 0
    
    def _log_change(self, lot_id: int, field: str, old_value, new_value):
        """Добавляет запись в лог изменений"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT change_log FROM lots WHERE id = ?", (lot_id,))
        row = cursor.fetchone()
        
        log_entry = {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "field": field,
            "old": old_value,
            "new": new_value
        }
        
        if row and row[0]:
            log = json.loads(row[0])
        else:
            log = []
        
        log.append(log_entry)
        
        cursor.execute("UPDATE lots SET change_log = ? WHERE id = ?", 
                      (json.dumps(log, ensure_ascii=False), lot_id))
    
    # ===== BUYERS =====
    
    def add_buyer(self, name: str, contact: Optional[str] = None, is_wholesale: bool = False) -> int:
        """Добавляет покупателя"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO buyers (name, contact, is_wholesale)
            VALUES (?, ?, ?)
        """, (name, contact, is_wholesale))
        self.conn.commit()
        return cursor.lastrowid
    
    def get_buyer(self, buyer_id: int) -> Optional[Dict]:
        """Получает покупателя по ID"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM buyers WHERE id = ?", (buyer_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_buyers(self) -> List[Dict]:
        """Получает всех покупателей"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM buyers ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]
    
    def update_buyer(self, buyer_id: int, **kwargs) -> bool:
        """Обновляет покупателя"""
        allowed_fields = ['name', 'contact', 'is_wholesale']
        updates = []
        values = []
        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f"{field} = ?")
                values.append(value)
        
        if not updates:
            return False
        
        values.append(buyer_id)
        cursor = self.conn.cursor()
        cursor.execute(f"UPDATE buyers SET {', '.join(updates)} WHERE id = ?", values)
        self.conn.commit()
        return cursor.rowcount > 0
    
    def delete_buyer(self, buyer_id: int) -> bool:
        """Удаляет покупателя"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM buyers WHERE id = ?", (buyer_id,))
        self.conn.commit()
        return cursor.rowcount > 0
    
    # ===== WRITEOFF REASONS =====
    
    def get_all_writeoff_reasons(self) -> List[Dict]:
        """Получает все причины списания"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM writeoff_reasons ORDER BY reason")
        return [dict(row) for row in cursor.fetchall()]
    
    # ===== STATISTICS =====
    
    def get_statistics(self) -> Dict:
        """Получает статистику по всем партиям"""
        cursor = self.conn.cursor()
        
        stats = {}
        
        # Общее количество партий по статусам
        cursor.execute("""
            SELECT status, COUNT(*) as count 
            FROM lots 
            GROUP BY status
        """)
        stats['by_status'] = {row['status']: row['count'] for row in cursor.fetchall()}
        
        # Финансовая сводка
        cursor.execute("""
            SELECT 
                COUNT(*) as total_lots,
                SUM(total_cost) as total_cost,
                SUM(sale_price) as total_revenue,
                SUM(profit) as total_profit,
                AVG(margin_percent) as avg_margin
            FROM lots 
            WHERE status = 'sold'
        """)
        row = cursor.fetchone()
        stats['financial'] = dict(row) if row else {}
        
        return stats
    
    def get_dashboard_stats(self) -> Dict:
        """Получает статистику для дашборда"""
        cursor = self.conn.cursor()
        
        stats = {}
        
        # Прибыль за текущий месяц
        current_month = datetime.now().strftime("%Y-%m")
        cursor.execute("""
            SELECT COALESCE(SUM(profit), 0) as profit
            FROM lots 
            WHERE status = 'sold' 
            AND strftime('%Y-%m', sale_datetime) = ?
        """, (current_month,))
        stats['monthly_profit'] = cursor.fetchone()['profit']
        
        # Готово к продаже
        cursor.execute("""
            SELECT COUNT(*) as count
            FROM lots 
            WHERE status IN ('ready', 'harvested')
        """)
        stats['ready_count'] = cursor.fetchone()['count']
        
        # В работе
        cursor.execute("""
            SELECT COUNT(*) as count
            FROM lots 
            WHERE status IN ('seeded', 'dark', 'light', 'growing')
        """)
        stats['in_progress_count'] = cursor.fetchone()['count']
        
        # % списаний
        cursor.execute("SELECT COUNT(*) as total FROM lots")
        total = cursor.fetchone()['total']
        cursor.execute("SELECT COUNT(*) as written_off FROM lots WHERE status = 'written_off'")
        written_off = cursor.fetchone()['written_off']
        
        if total > 0:
            stats['writeoff_percent'] = (written_off / total) * 100
        else:
            stats['writeoff_percent'] = 0
        
        return stats
    
    def get_lots_filtered(self, variety_id: Optional[int] = None, 
                         status: Optional[str] = None,
                         date_from: Optional[str] = None,
                         date_to: Optional[str] = None) -> List[Dict]:
        """Получает партии с фильтрами"""
        cursor = self.conn.cursor()
        
        query = """
            SELECT l.*, v.name as variety_name 
            FROM lots l
            LEFT JOIN varieties v ON l.variety_id = v.id
            WHERE 1=1
        """
        params = []
        
        if variety_id:
            query += " AND l.variety_id = ?"
            params.append(variety_id)
        
        if status:
            query += " AND l.status = ?"
            params.append(status)
        
        if date_from:
            query += " AND DATE(l.sow_datetime) >= ?"
            params.append(date_from)
        
        if date_to:
            query += " AND DATE(l.sow_datetime) <= ?"
            params.append(date_to)
        
        query += " ORDER BY l.sow_datetime DESC"
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def get_variety_by_id(self, variety_id: int) -> Optional[Dict]:
        """Получает сорт по ID"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM varieties WHERE id = ?", (variety_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_pickable_lots_for_variety(self, variety_id: int) -> List[Dict]:
        """Лоты ready/harvested, не зарезервированные активными заказами (draft/picking)."""
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT l.*, v.name as variety_name
            FROM lots l
            LEFT JOIN varieties v ON l.variety_id = v.id
            WHERE l.variety_id = ?
              AND l.status IN ('ready', 'harvested')
              AND NOT EXISTS (
                  SELECT 1 FROM order_line_lots oll
                  JOIN order_lines ol ON oll.order_line_id = ol.id
                  JOIN orders o ON ol.order_id = o.id
                  WHERE oll.lot_id = l.id
                    AND o.status IN ('draft', 'picking')
              )
            ORDER BY datetime(l.sow_datetime) ASC
            """,
            (variety_id,),
        )
        return [dict(row) for row in cursor.fetchall()]

    # ===== APP SETTINGS =====

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        if row:
            return row[0]
        return default

    def set_setting(self, key: str, value: str) -> None:
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO app_settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (key, value))
        self.conn.commit()

    # ===== ORDERS =====

    def create_order(self, buyer_id: int, notes: Optional[str] = None) -> int:
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO orders (buyer_id, notes, status)
            VALUES (?, ?, 'draft')
        """, (buyer_id, notes))
        self.conn.commit()
        return int(cursor.lastrowid)

    def add_order_line(self, order_id: int, variety_id: int, qty: int = 1) -> int:
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO order_lines (order_id, variety_id, qty)
            VALUES (?, ?, ?)
        """, (order_id, variety_id, max(1, qty)))
        self.conn.commit()
        return int(cursor.lastrowid)

    def delete_order_line(self, line_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM order_lines WHERE id = ?", (line_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def delete_order(self, order_id: int) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_orders(self, status: Optional[str] = None) -> List[Dict]:
        cursor = self.conn.cursor()
        if status:
            cursor.execute("""
                SELECT o.*, b.name as buyer_name, b.contact as buyer_contact
                FROM orders o
                LEFT JOIN buyers b ON o.buyer_id = b.id
                WHERE o.status = ?
                ORDER BY o.created_at DESC
            """, (status,))
        else:
            cursor.execute("""
                SELECT o.*, b.name as buyer_name, b.contact as buyer_contact
                FROM orders o
                LEFT JOIN buyers b ON o.buyer_id = b.id
                ORDER BY o.created_at DESC
            """)
        return [dict(row) for row in cursor.fetchall()]

    def get_order(self, order_id: int) -> Optional[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT o.*, b.name as buyer_name, b.contact as buyer_contact,
                   b.is_wholesale as buyer_is_wholesale
            FROM orders o
            LEFT JOIN buyers b ON o.buyer_id = b.id
            WHERE o.id = ?
        """, (order_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_order_lines(self, order_id: int) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT ol.*, v.name as variety_name, v.default_sale_price
            FROM order_lines ol
            LEFT JOIN varieties v ON ol.variety_id = v.id
            WHERE ol.order_id = ?
            ORDER BY ol.id
        """, (order_id,))
        return [dict(row) for row in cursor.fetchall()]

    def get_line_assignments(self, order_line_id: int) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT oll.*, l.lot_code, l.status as lot_status
            FROM order_line_lots oll
            JOIN lots l ON oll.lot_id = l.id
            WHERE oll.order_line_id = ?
            ORDER BY oll.id
        """, (order_line_id,))
        return [dict(row) for row in cursor.fetchall()]

    def get_order_assignments_flat(self, order_id: int) -> List[Dict]:
        rows: List[Dict] = []
        for line in self.get_order_lines(order_id):
            for a in self.get_line_assignments(line["id"]):
                merged = dict(a)
                merged["variety_name"] = line.get("variety_name")
                merged["qty_line"] = line.get("qty")
                rows.append(merged)
        return rows

    def attach_lot_to_order_line(self, order_line_id: int, lot_id: int, unit_price: float) -> bool:
        cursor = self.conn.cursor()
        line = cursor.execute(
            "SELECT ol.order_id, ol.variety_id, ol.qty FROM order_lines ol WHERE ol.id = ?",
            (order_line_id,),
        ).fetchone()
        if not line:
            return False
        order_id = line["order_id"]
        order_row = cursor.execute(
            "SELECT status FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if not order_row or order_row["status"] in ("completed", "cancelled"):
            return False

        occupied = cursor.execute(
            """
            SELECT 1 FROM order_line_lots oll
            JOIN order_lines ol ON oll.order_line_id = ol.id
            JOIN orders o ON ol.order_id = o.id
            WHERE oll.lot_id = ? AND o.status IN ('draft','picking') AND o.id != ?
            """,
            (lot_id, order_id),
        ).fetchone()
        if occupied:
            return False

        lot_row = cursor.execute(
            "SELECT id, variety_id, status FROM lots WHERE id = ?", (lot_id,)
        ).fetchone()
        if not lot_row:
            return False
        if lot_row["variety_id"] != line["variety_id"]:
            return False
        if lot_row["status"] not in ("ready", "harvested"):
            return False

        cur_assigned = cursor.execute(
            "SELECT COUNT(*) FROM order_line_lots WHERE order_line_id = ?",
            (order_line_id,),
        ).fetchone()[0]
        if cur_assigned >= line["qty"]:
            return False

        try:
            cursor.execute(
                """
                INSERT INTO order_line_lots (order_line_id, lot_id, unit_price)
                VALUES (?, ?, ?)
                """,
                (order_line_id, lot_id, unit_price),
            )
            cursor.execute(
                """
                UPDATE orders SET status = 'picking'
                WHERE id = ? AND status = 'draft'
                """,
                (order_id,),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            self.conn.rollback()
            return False

    def remove_line_lot_assignment(self, assignment_id: int) -> bool:
        cursor = self.conn.cursor()
        row = cursor.execute(
            """
            SELECT ol.order_id FROM order_line_lots oll
            JOIN order_lines ol ON oll.order_line_id = ol.id
            WHERE oll.id = ?
            """,
            (assignment_id,),
        ).fetchone()
        if not row:
            return False
        order_id = row["order_id"]
        cursor.execute("DELETE FROM order_line_lots WHERE id = ?", (assignment_id,))
        self.conn.commit()
        self.refresh_order_phase(order_id)
        return True

    def refresh_order_phase(self, order_id: int):
        """Если привязок не осталось — переводим заказ из picking в draft."""
        cursor = self.conn.cursor()
        cnt = cursor.execute(
            """
            SELECT COUNT(*) FROM order_line_lots oll
            JOIN order_lines ol ON oll.order_line_id = ol.id
            WHERE ol.order_id = ?
            """,
            (order_id,),
        ).fetchone()[0]
        ord_row = cursor.execute(
            "SELECT status FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if ord_row and ord_row["status"] == "picking" and cnt == 0:
            cursor.execute(
                "UPDATE orders SET status = 'draft' WHERE id = ?", (order_id,)
            )
            self.conn.commit()

    def detach_all_assignments_for_order(self, order_id: int):
        cursor = self.conn.cursor()
        cursor.execute(
            """
            DELETE FROM order_line_lots WHERE order_line_id IN (
                SELECT id FROM order_lines WHERE order_id = ?
            )
            """,
            (order_id,),
        )
        cursor.execute(
            """
            UPDATE orders SET status = 'draft'
            WHERE id = ? AND status IN ('draft','picking')
            """,
            (order_id,),
        )
        self.conn.commit()

    def update_order_notes(self, order_id: int, notes: Optional[str]):
        cursor = self.conn.cursor()
        cursor.execute("UPDATE orders SET notes = ? WHERE id = ?", (notes, order_id))
        self.conn.commit()

    def cancel_order(self, order_id: int) -> Tuple[bool, str]:
        ord_row = self.get_order(order_id)
        if not ord_row:
            return False, "Заказ не найден"
        if ord_row["status"] in ("completed", "cancelled"):
            return False, "Заказ уже закрыт"
        cursor = self.conn.cursor()
        cursor.execute(
            """
            DELETE FROM order_line_lots WHERE order_line_id IN (
                SELECT id FROM order_lines WHERE order_id = ?
            )
            """,
            (order_id,),
        )
        cursor.execute(
            "UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,)
        )
        self.conn.commit()
        return True, ""

    def update_order_status(self, order_id: int, status: str):
        cursor = self.conn.cursor()
        cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        self.conn.commit()

    def complete_order_sale(self, order_id: int) -> Tuple[bool, str]:
        order = self.get_order(order_id)
        if not order:
            return False, "Заказ не найден"
        if order["status"] in ("completed", "cancelled"):
            return False, "Заказ уже закрыт"

        buyer = self.get_buyer(order["buyer_id"])
        buyer_name = buyer["name"] if buyer else None
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        lines = self.get_order_lines(order_id)
        if not lines:
            return False, "В заказе нет позиций"

        for line in lines:
            assign = self.get_line_assignments(line["id"])
            if len(assign) < line["qty"]:
                vn = line.get("variety_name") or ""
                return False, (
                    f"Не все лотки подобраны: {vn} ({len(assign)}/{line['qty']})"
                )

        for line in lines:
            for assign in self.get_line_assignments(line["id"]):
                lot_id = assign["lot_id"]
                price = float(assign["unit_price"])
                self.update_lot_finances(
                    lot_id,
                    sale_price=price,
                    buyer_name=buyer_name,
                )
                self.update_lot_status(lot_id, "sold", now)

        self.update_order_status(order_id, "completed")
        return True, ""
