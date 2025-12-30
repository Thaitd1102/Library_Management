"""
Migration: Thêm column image vào bảng books
"""
from sqlalchemy import text
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database import SessionLocal

def migrate():
    """Thêm column image vào bảng books"""
    db = SessionLocal()
    try:
        # Kiểm tra xem column đã tồn tại chưa
        check_query = text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='books' AND column_name='image'
        """)
        
        result = db.execute(check_query).fetchone()
        
        if result:
            print("Column 'image' đã tồn tại trong bảng books!")
            return
        
        # Thêm column image
        alter_query = text("""
            ALTER TABLE books 
            ADD COLUMN image VARCHAR(255)
        """)
        
        db.execute(alter_query)
        db.commit()
        print("✓ Đã thêm column 'image' vào bảng books thành công!")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Lỗi khi migration: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    print("Bắt đầu migration: Thêm column image vào bảng books...")
    migrate()
