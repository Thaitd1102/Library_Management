"""
Base module cho database
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import get_config

# Lấy cấu hình
Config = get_config()

# Tạo engine
engine = create_engine(
    Config.DATABASE_URL,
    echo=Config.DEBUG,
    pool_pre_ping=True,
    pool_recycle=3600
)

# Tạo SessionLocal
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)

# Tạo Base class cho models
Base = declarative_base()


def get_db():
    """
    Dependency để lấy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Khởi tạo database - tạo tất cả các bảng
    """
    Base.metadata.create_all(bind=engine)
    print("Database initialized successfully!")


def drop_db():
    """
    Xóa tất cả các bảng trong database
    """
    Base.metadata.drop_all(bind=engine)
    print("Database dropped successfully!")
