"""
Migration: Thêm columns is_lost và return_notes vào borrow_details
"""
from sqlalchemy import text
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database import SessionLocal

def migrate():
    """Thêm columns is_lost và return_notes vào borrow_details"""
    db = SessionLocal()
    try:
        # Kiểm tra và thêm is_lost
        check_query = text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='borrow_details' AND column_name='is_lost'
        """)
        
        result = db.execute(check_query).fetchone()
        
        if not result:
            alter_query = text("""
                ALTER TABLE borrow_details 
                ADD COLUMN is_lost BOOLEAN DEFAULT FALSE
            """)
            db.execute(alter_query)
            print("✓ Đã thêm column 'is_lost' vào bảng borrow_details")
        else:
            print("Column 'is_lost' đã tồn tại trong bảng borrow_details!")
        
        # Kiểm tra và thêm return_notes
        check_query2 = text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='borrow_details' AND column_name='return_notes'
        """)
        
        result2 = db.execute(check_query2).fetchone()
        
        if not result2:
            alter_query2 = text("""
                ALTER TABLE borrow_details 
                ADD COLUMN return_notes TEXT
            """)
            db.execute(alter_query2)
            print("✓ Đã thêm column 'return_notes' vào bảng borrow_details")
        else:
            print("Column 'return_notes' đã tồn tại trong bảng borrow_details!")
        
        db.commit()
        print("✓ Migration hoàn thành!")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Lỗi khi migration: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    print("Bắt đầu migration: Thêm columns vào borrow_details...")
    migrate()
