import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-smartg'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:root@localhost:3306/smartg_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Gas Thresholds (ppm/Raw ADC)
    GAS_SAFE_THRESHOLD = 1400
    GAS_WARNING_THRESHOLD = 1500
    GAS_CRITICAL_THRESHOLD = 2000
    
    # Reports
    REPORTS_DIR = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'reports')
    
    # Telegram config (Set to None to just log messages in development)
    TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
