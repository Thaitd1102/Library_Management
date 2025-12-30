"""
Migration: Thêm cột notes vào borrow_slips
Chạy: python migrations/add_borrow_slip_notes.py
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from config.settings import Config

def migrate():
    engine = create_engine(Config.DATABASE_URL)
    
    with engine.connect() as conn:
        try:
            print("Đang thêm cột notes vào borrow_slips...")
            
            conn.execute(text("""
                ALTER TABLE borrow_slips 
                ADD COLUMN IF NOT EXISTS notes VARCHAR(500)
            """))
            
            conn.commit()
            print("✅ Đã thêm cột notes thành công!")
            
        except Exception as e:
            conn.rollback()
            print(f"❌ Lỗi: {e}")
            raise

if __name__ == "__main__":
    migrate()
