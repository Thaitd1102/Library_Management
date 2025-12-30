"""
Migration: Thêm lowercase values vào bookstatus và bookcondition enum
Chạy: python migrations/update_book_status_enum.py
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
            print("Đang thêm lowercase values vào bookstatus enum...")
            
            # Thêm lowercase values vào bookstatus enum
            status_values = ['available', 'borrowed', 'reserved', 'maintenance', 'lost']
            for val in status_values:
                try:
                    conn.execute(text(f"ALTER TYPE bookstatus ADD VALUE IF NOT EXISTS '{val}'"))
                    conn.commit()
                    print(f"  ✓ Đã thêm '{val}'")
                except Exception as e:
                    if "already exists" in str(e):
                        print(f"  - '{val}' đã tồn tại")
                    else:
                        print(f"  ✗ Lỗi khi thêm '{val}': {e}")
            
            print("\nĐang thêm lowercase values vào bookcondition enum...")
            
            # Thêm lowercase values vào bookcondition enum  
            condition_values = ['new', 'good', 'fair', 'poor', 'damaged']
            for val in condition_values:
                try:
                    conn.execute(text(f"ALTER TYPE bookcondition ADD VALUE IF NOT EXISTS '{val}'"))
                    conn.commit()
                    print(f"  ✓ Đã thêm '{val}'")
                except Exception as e:
                    if "already exists" in str(e):
                        print(f"  - '{val}' đã tồn tại")
                    else:
                        print(f"  ✗ Lỗi khi thêm '{val}': {e}")
            
            print("\n✅ Migration enum thành công!")
            print("\nBây giờ chạy: python migrations/update_book_copy_status_lowercase.py")
            
        except Exception as e:
            print(f"\n❌ Lỗi: {e}")
            raise

if __name__ == "__main__":
    migrate()
