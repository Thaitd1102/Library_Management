"""
Migration: Cập nhật book_copies status và condition về lowercase
Chạy: python migrations/update_book_copy_status_lowercase.py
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
            print("Đang cập nhật book_copies status về lowercase...")
            
            # Cập nhật từng status riêng lẻ
            updates = [
                ("AVAILABLE", "available"),
                ("BORROWED", "borrowed"),
                ("RESERVED", "reserved"),
                ("MAINTENANCE", "maintenance"),
                ("LOST", "lost")
            ]
            
            total_status = 0
            for old_val, new_val in updates:
                result = conn.execute(text(f"""
                    UPDATE book_copies 
                    SET status = '{new_val}'
                    WHERE status::text = '{old_val}'
                """))
                if result.rowcount > 0:
                    print(f"  - Cập nhật {result.rowcount} bản ghi từ {old_val} → {new_val}")
                    total_status += result.rowcount
            
            print(f"✓ Tổng cộng đã cập nhật {total_status} bản ghi status")
            
            # Cập nhật condition
            conditions = [
                ("NEW", "new"),
                ("GOOD", "good"),
                ("FAIR", "fair"),
                ("POOR", "poor"),
                ("DAMAGED", "damaged")
            ]
            
            total_condition = 0
            for old_val, new_val in conditions:
                result = conn.execute(text(f"""
                    UPDATE book_copies 
                    SET condition = '{new_val}'
                    WHERE condition::text = '{old_val}'
                """))
                if result.rowcount > 0:
                    print(f"  - Cập nhật {result.rowcount} bản ghi từ {old_val} → {new_val}")
                    total_condition += result.rowcount
            
            print(f"✓ Tổng cộng đã cập nhật {total_condition} bản ghi condition")
            
            conn.commit()
            print("\n✅ Migration thành công!")
            
        except Exception as e:
            conn.rollback()
            print(f"\n❌ Lỗi: {e}")
            raise

if __name__ == "__main__":
    migrate()
