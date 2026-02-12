import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Database configuration
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DB = os.getenv('MYSQL_DB', 'diet_tracker')
    
    # Flask configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'diet-tracker-secret-key-2024')
    
    # Session configuration
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour