"""
Migration: Đổi borrow_date, due_date, return_date từ Date sang DateTime
Để hỗ trợ mượn sách theo giờ
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy import text
from app.database import SessionLocal


def upgrade():
    """Đổi Date thành DateTime (TIMESTAMP)"""
    db = SessionLocal()
    try:
        print("Đang chuyển đổi borrow_date, due_date, return_date sang TIMESTAMP...")
        
        # Chuyển đổi các cột từ DATE sang TIMESTAMP
        # PostgreSQL sẽ tự động thêm 00:00:00 cho các date hiện tại
        db.execute(text("""
            ALTER TABLE borrow_slips 
            ALTER COLUMN borrow_date TYPE TIMESTAMP USING borrow_date::TIMESTAMP;
        """))
        
        db.execute(text("""
            ALTER TABLE borrow_slips 
            ALTER COLUMN due_date TYPE TIMESTAMP USING due_date::TIMESTAMP;
        """))
        
        db.execute(text("""
            ALTER TABLE borrow_slips 
            ALTER COLUMN return_date TYPE TIMESTAMP USING return_date::TIMESTAMP;
        """))
        
        db.commit()
        print("✓ Đã chuyển đổi thành công!")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Lỗi: {e}")
        raise
    finally:
        db.close()


def downgrade():
    """Đổi ngược lại DateTime thành Date"""
    db = SessionLocal()
    try:
        print("Đang chuyển đổi ngược lại sang DATE...")
        
        db.execute(text("""
            ALTER TABLE borrow_slips 
            ALTER COLUMN borrow_date TYPE DATE USING borrow_date::DATE;
        """))
        
        db.execute(text("""
            ALTER TABLE borrow_slips 
            ALTER COLUMN due_date TYPE DATE USING due_date::DATE;
        """))
        
        db.execute(text("""
            ALTER TABLE borrow_slips 
            ALTER COLUMN return_date TYPE DATE USING return_date::DATE;
        """))
        
        db.commit()
        print("✓ Đã rollback thành công!")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Lỗi: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        downgrade()
    else:
        upgrade()
