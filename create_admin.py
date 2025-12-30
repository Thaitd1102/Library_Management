"""
Script để tạo admin mặc định
"""
import sys
import os

# Thêm thư mục gốc vào path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database import SessionLocal, init_db, drop_db
from app.models import Employee, EmployeeRole


def create_default_admin():
    """Tạo admin mặc định với sdt 0374888274, mk 123456"""
    db = SessionLocal()
    
    try:
        # Kiểm tra xem admin đã tồn tại chưa
        existing_admin = db.query(Employee).filter(Employee.phone == '0374888274').first()
        
        if existing_admin:
            print("✓ Admin đã tồn tại!")
            print(f"  - Tên: {existing_admin.full_name}")
            print(f"  - SĐT: {existing_admin.phone}")
            print(f"  - Username: {existing_admin.username}")
            return
        
        # Tạo admin mới
        admin = Employee(
            employee_code="ADMIN001",
            full_name="Administrator",
            phone="0374888274",
            email="admin@library.com",
            username="admin",
            position="Quản trị viên",
            role=EmployeeRole.ADMIN
        )
        admin.set_password("123456")
        
        db.add(admin)
        db.commit()
        
        print("\n" + "="*60)
        print("✓ Tạo admin mặc định thành công!")
        print("="*60)
        print(f"  Họ tên:      {admin.full_name}")
        print(f"  SĐT:         {admin.phone}")
        print(f"  Username:    {admin.username}")
        print(f"  Mật khẩu:    123456")
        print(f"  Vai trò:     ADMIN")
        print("="*60 + "\n")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Lỗi: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    print("\n🔧 Khởi tạo database và tạo admin mặc định...\n")
    
    # Hỏi người dùng có muốn xóa database cũ không
    response = input("⚠️  Bạn có muốn XÓA database cũ và tạo lại? (yes/no): ").strip().lower()
    
    if response == 'yes':
        try:
            print("\n🗑️  Đang xóa database cũ...")
            drop_db()
        except Exception as e:
            print(f"⚠️  {e}")
    
    # Khởi tạo database
    try:
        print("📦 Đang tạo bảng mới...")
        init_db()
        print("✓ Database đã được khởi tạo\n")
    except Exception as e:
        print(f"⚠️  Database có thể đã tồn tại: {e}\n")
    
    # Tạo admin
    create_default_admin()
    
    print("Hoàn thành! Bạn có thể đăng nhập với:")
    print("  - SĐT: 0374888274")
    print("  - Mật khẩu: 123456\n")
