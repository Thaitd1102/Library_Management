"""
Cấu hình ứng dụng quản lý thư viện
"""
import os
from dotenv import load_dotenv

# Load biến môi trường từ file .env
load_dotenv()


class Config:
    """Cấu hình cơ sở"""
    # Database
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = os.getenv('DB_PORT', '3306')
    DB_NAME = os.getenv('DB_NAME', 'library_management')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    
    # Tạo DATABASE_URL
    DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    # Application
    APP_ENV = os.getenv('APP_ENV', 'development')
    DEBUG = os.getenv('DEBUG', 'True') == 'True'
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production-123456789')
    JWT_ACCESS_TOKEN_EXPIRES = 3600  # 1 giờ
    JWT_REFRESH_TOKEN_EXPIRES = 2592000  # 30 ngày


class DevelopmentConfig(Config):
    """Cấu hình môi trường phát triển"""
    DEBUG = True


class ProductionConfig(Config):
    """Cấu hình môi trường production"""
    DEBUG = False


# Chọn cấu hình dựa trên môi trường
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config():
    """Lấy cấu hình theo môi trường"""
    env = os.getenv('APP_ENV', 'development')
    return config.get(env, config['default'])
