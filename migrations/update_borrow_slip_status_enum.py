"""
Migration: Cập nhật enum borrowslipstatus thêm PENDING, BORROWED, RETURNED
"""
import sys
import os

# Thêm thư mục gốc vào sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.database import SessionLocal

def migrate():
    """Thêm các giá trị mới vào enum borrowslipstatus"""
    db = SessionLocal()
    try:
        print("Bắt đầu cập nhật enum borrowslipstatus...")
        
        # Thêm giá trị PENDING
        try:
            db.execute(text("ALTER TYPE borrowslipstatus ADD VALUE IF NOT EXISTS 'pending'"))
            print("✓ Đã thêm 'pending'")
        except Exception as e:
            print(f"  'pending': {e}")
        
        # Thêm giá trị BORROWED
        try:
            db.execute(text("ALTER TYPE borrowslipstatus ADD VALUE IF NOT EXISTS 'borrowed'"))
            print("✓ Đã thêm 'borrowed'")
        except Exception as e:
            print(f"  'borrowed': {e}")
        
        # Thêm giá trị RETURNED
        try:
            db.execute(text("ALTER TYPE borrowslipstatus ADD VALUE IF NOT EXISTS 'returned'"))
            print("✓ Đã thêm 'returned'")
        except Exception as e:
            print(f"  'returned': {e}")
        
        # Thêm giá trị CANCELLED
        try:
            db.execute(text("ALTER TYPE borrowslipstatus ADD VALUE IF NOT EXISTS 'cancelled'"))
            print("✓ Đã thêm 'cancelled'")
        except Exception as e:
            print(f"  'cancelled': {e}")
        
        db.commit()
        print("\n✓ Migration hoàn tất!")
        print("\nLưu ý: PostgreSQL không cho phép xóa giá trị enum, các giá trị cũ (active, completed, overdue) vẫn còn.")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Lỗi: {e}")
        raise
    finally:
        db.close()

if __name__ == '__main__':
    print("Migration: Cập nhật enum borrowslipstatus")
    migrate()
