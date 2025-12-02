# POS System Configuration
class Config:
    # Database settings
    DATABASE_NAME = 'supermarket.db'
    
    # Receipt settings
    STORE_NAME = "SUPERMART GROCERY"
    STORE_ADDRESS = "123 Main Street, Cityville"
    STORE_PHONE = "(555) 123-4567"
    
    # Tax settings
    TAX_RATE = 0.08  # 8%
    
    # Inventory settings
    LOW_STOCK_THRESHOLD = 10
    CRITICAL_STOCK_THRESHOLD = 5
    
    # Barcode settings
    BARCODE_DIRECTORY = "barcodes/"
    
    # Backup settings
    AUTO_BACKUP = True
    BACKUP_INTERVAL_HOURS = 24