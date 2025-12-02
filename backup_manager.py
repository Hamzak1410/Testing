import sqlite3
import shutil
import datetime
import os

class BackupManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self.backup_dir = "backups/"
        os.makedirs(self.backup_dir, exist_ok=True)
    
    def create_backup(self):
        """Create a backup of the database"""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = f"{self.backup_dir}supermarket_backup_{timestamp}.db"
        
        try:
            shutil.copy2(self.db_path, backup_file)
            print(f"Backup created: {backup_file}")
            return True
        except Exception as e:
            print(f"Backup failed: {e}")
            return False
    
    def restore_backup(self, backup_file):
        """Restore database from backup"""
        try:
            shutil.copy2(backup_file, self.db_path)
            print("Backup restored successfully!")
            return True
        except Exception as e:
            print(f"Restore failed: {e}")
            return False