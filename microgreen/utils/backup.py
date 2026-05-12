import shutil
import os
from datetime import datetime
import schedule


class BackupManager:
    """Менеджер автоматических бэкапов"""
    
    def __init__(self, db_path: str = "microgreen.db", backup_dir: str = "backups"):
        self.db_path = db_path
        self.backup_dir = backup_dir
        
        os.makedirs(backup_dir, exist_ok=True)
    
    def create_backup(self) -> str:
        """Создает бэкап базы данных"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"microgreen_backup_{timestamp}.db"
        backup_path = os.path.join(self.backup_dir, backup_filename)
        
        shutil.copy2(self.db_path, backup_path)
        return backup_path
    
    def cleanup_old_backups(self, keep_count: int = 10):
        """Удаляет старые бэкапы, оставляя только последние keep_count"""
        backups = []
        for filename in os.listdir(self.backup_dir):
            if filename.startswith("microgreen_backup_") and filename.endswith(".db"):
                filepath = os.path.join(self.backup_dir, filename)
                backups.append((filepath, os.path.getmtime(filepath)))
        
        # Сортируем по времени создания (новые в конце)
        backups.sort(key=lambda x: x[1])
        
        # Удаляем старые бэкапы
        if len(backups) > keep_count:
            for filepath, _ in backups[:-keep_count]:
                os.remove(filepath)
    
    def schedule_daily_backup(self, time_str: str = "02:00"):
        """Планирует ежедневный бэкап в указанное время"""
        schedule.every().day.at(time_str).do(self._scheduled_backup)
    
    def schedule_hourly_backup(self):
        """Планирует ежечасный бэкап"""
        schedule.every().hour.do(self._scheduled_backup)
    
    def _scheduled_backup(self):
        """Выполняется по расписанию"""
        try:
            backup_path = self.create_backup()
            self.cleanup_old_backups()
            print(f"Backup created: {backup_path}")
        except Exception as e:
            print(f"Backup failed: {e}")
    
    def check_and_run(self):
        """Проверяет и выполняет запланированные задачи (вызывать через after())"""
        schedule.run_pending()
    
    def restore_backup(self, backup_path: str) -> bool:
        """Восстанавливает базу из бэкапа"""
        try:
            shutil.copy2(backup_path, self.db_path)
            return True
        except Exception as e:
            print(f"Restore failed: {e}")
            return False
    
    def get_available_backups(self) -> list:
        """Возвращает список доступных бэкапов"""
        backups = []
        for filename in os.listdir(self.backup_dir):
            if filename.startswith("microgreen_backup_") and filename.endswith(".db"):
                filepath = os.path.join(self.backup_dir, filename)
                backups.append({
                    'filename': filename,
                    'path': filepath,
                    'size': os.path.getsize(filepath),
                    'created': datetime.fromtimestamp(os.path.getmtime(filepath))
                })
        
        # Сортируем по времени создания (новые первыми)
        backups.sort(key=lambda x: x['created'], reverse=True)
        return backups
