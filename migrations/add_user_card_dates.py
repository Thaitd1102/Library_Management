"""
Migration: Thêm card_issue_date và card_expiry_date vào bảng users
"""
import sys
import os

# Thêm thư mục gốc vào sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.database import SessionLocal

def migrate():
    """Thêm các cột card_issue_date và card_expiry_date"""
    db = SessionLocal()
    try:
        # Kiểm tra xem cột đã tồn tại chưa
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='users' AND column_name='card_issue_date'
        """))
        
        if result.fetchone() is None:
            print("Thêm cột card_issue_date...")
            db.execute(text("ALTER TABLE users ADD COLUMN card_issue_date DATE"))
            print("✓ Đã thêm card_issue_date")
        else:
            print("Cột card_issue_date đã tồn tại")
        
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='users' AND column_name='card_expiry_date'
        """))
        
        if result.fetchone() is None:
            print("Thêm cột card_expiry_date...")
            db.execute(text("ALTER TABLE users ADD COLUMN card_expiry_date DATE"))
            print("✓ Đã thêm card_expiry_date")
        else:
            print("Cột card_expiry_date đã tồn tại")
        
        db.commit()
        print("\n✓ Migration hoàn tất!")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Lỗi: {e}")
        raise
    finally:
        db.close()

if __name__ == '__main__':
    print("Bắt đầu migration: Thêm card_issue_date và card_expiry_date")
    migrate()
