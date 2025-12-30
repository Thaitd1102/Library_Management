"""
Main Application - Hệ thống quản lý thư viện
"""
import sys
from datetime import date, timedelta
from app.database import init_db, drop_db, SessionLocal
from app.models import (
    User, Employee, Publisher, Category, Author, 
    Book, BookCopy, BorrowSlip, BorrowDetail, Fine,
    CardStatus, BookStatus, BookCondition, BorrowSlipStatus, FineStatus
)


def create_sample_data():
    """Tạo dữ liệu mẫu cho hệ thống"""
    db = SessionLocal()
    
    try:
        print("\n=== Tạo dữ liệu mẫu ===")
        
        # 1. Tạo Categories
        print("\n1. Tạo thể loại sách...")
        categories = [
            Category(category_code="TT", category_name="Tiểu thuyết", description="Sách tiểu thuyết văn học"),
            Category(category_code="KH", category_name="Khoa học", description="Sách khoa học tự nhiên"),
            Category(category_code="LS", category_name="Lịch sử", description="Sách lịch sử"),
            Category(category_code="KT", category_name="Kinh tế", description="Sách kinh tế và quản lý"),
        ]
        db.add_all(categories)
        db.commit()
        print(f"   ✓ Đã tạo {len(categories)} thể loại")
        
        # 2. Tạo Publishers
        print("\n2. Tạo nhà xuất bản...")
        publishers = [
            Publisher(publisher_name="NXB Trẻ", country="Việt Nam", address="161B Lý Chính Thắng, Q.3, TP.HCM", phone="0283932733"),
            Publisher(publisher_name="NXB Kim Đồng", country="Việt Nam", address="55 Quang Trung, Hai Bà Trưng, Hà Nội", phone="0243942744"),
            Publisher(publisher_name="NXB Văn học", country="Việt Nam", address="18 Nguyễn Trường Tộ, Hà Nội", phone="0243822632"),
        ]
        db.add_all(publishers)
        db.commit()
        print(f"   ✓ Đã tạo {len(publishers)} nhà xuất bản")
        
        # 3. Tạo Authors
        print("\n3. Tạo tác giả...")
        authors = [
            Author(full_name="Nguyễn Nhật Ánh", date_of_birth=date(1955, 5, 7), nationality="Việt Nam", biography="Nhà văn nổi tiếng Việt Nam"),
            Author(full_name="Nam Cao", date_of_birth=date(1915, 10, 29), nationality="Việt Nam", biography="Nhà văn hiện thực"),
            Author(full_name="Tô Hoài", date_of_birth=date(1920, 9, 27), nationality="Việt Nam", biography="Nhà văn thiếu nhi"),
        ]
        db.add_all(authors)
        db.commit()
        print(f"   ✓ Đã tạo {len(authors)} tác giả")
        
        # 4. Tạo Books
        print("\n4. Tạo đầu sách...")
        books = [
            Book(
                isbn="978-8934974173",
                title="Tôi thấy hoa vàng trên cỏ xanh",
                publication_year=2010,
                language="Tiếng Việt",
                pages=368,
                description="Truyện về tuổi thơ",
                category_id=categories[0].category_id,
                publisher_id=publishers[0].publisher_id
            ),
            Book(
                isbn="978-8934974180",
                title="Cho tôi xin một vé đi tuổi thơ",
                publication_year=2012,
                language="Tiếng Việt",
                pages=280,
                description="Kỷ niệm tuổi thơ",
                category_id=categories[0].category_id,
                publisher_id=publishers[0].publisher_id
            ),
        ]
        db.add_all(books)
        db.commit()
        
        # Gán tác giả cho sách
        books[0].authors.append(authors[0])
        books[1].authors.append(authors[0])
        db.commit()
        print(f"   ✓ Đã tạo {len(books)} đầu sách")
        
        # 5. Tạo Book Copies
        print("\n5. Tạo bản sao sách...")
        book_copies = [
            BookCopy(barcode="BC001", book_id=books[0].book_id, status=BookStatus.AVAILABLE, 
                    location="Kệ A1", condition=BookCondition.NEW, purchase_date=date(2023, 1, 15)),
            BookCopy(barcode="BC002", book_id=books[0].book_id, status=BookStatus.AVAILABLE,
                    location="Kệ A1", condition=BookCondition.GOOD, purchase_date=date(2023, 1, 15)),
            BookCopy(barcode="BC003", book_id=books[1].book_id, status=BookStatus.AVAILABLE,
                    location="Kệ A2", condition=BookCondition.NEW, purchase_date=date(2023, 2, 10)),
        ]
        db.add_all(book_copies)
        db.commit()
        print(f"   ✓ Đã tạo {len(book_copies)} bản sao sách")
        
        # 6. Tạo Users
        print("\n6. Tạo độc giả...")
        users = [
            User(card_number="DG001", full_name="Nguyễn Văn A", phone="0901234567", 
                email="nguyenvana@email.com", address="123 Đường ABC, TP.HCM", card_status=CardStatus.ACTIVE),
            User(card_number="DG002", full_name="Trần Thị B", phone="0912345678",
                email="tranthib@email.com", address="456 Đường XYZ, Hà Nội", card_status=CardStatus.ACTIVE),
        ]
        db.add_all(users)
        db.commit()
        print(f"   ✓ Đã tạo {len(users)} độc giả")
        
        # 7. Tạo Employees
        print("\n7. Tạo nhân viên...")
        employees = [
            Employee(employee_code="NV001", full_name="Lê Văn C", position="Thủ thư", 
                    email="levanc@library.com", username="levanc"),
            Employee(employee_code="NV002", full_name="Phạm Thị D", position="Quản lý",
                    email="phamthid@library.com", username="phamthid"),
        ]
        db.add_all(employees)
        db.commit()
        print(f"   ✓ Đã tạo {len(employees)} nhân viên")
        
        # 8. Tạo Borrow Slips
        print("\n8. Tạo phiếu mượn...")
        borrow_slips = [
            BorrowSlip(
                slip_code="PM001",
                borrow_date=date(2024, 12, 1),
                due_date=date(2024, 12, 15),
                status=BorrowSlipStatus.ACTIVE,
                user_id=users[0].user_id,
                employee_id=employees[0].employee_id
            ),
        ]
        db.add_all(borrow_slips)
        db.commit()
        print(f"   ✓ Đã tạo {len(borrow_slips)} phiếu mượn")
        
        # 9. Tạo Borrow Details
        print("\n9. Tạo chi tiết mượn...")
        borrow_details = [
            BorrowDetail(
                slip_id=borrow_slips[0].slip_id,
                copy_id=book_copies[0].copy_id,
                condition_borrowed="Tốt",
                status="borrowed"
            ),
        ]
        db.add_all(borrow_details)
        
        # Cập nhật trạng thái sách
        book_copies[0].status = BookStatus.BORROWED
        db.commit()
        print(f"   ✓ Đã tạo {len(borrow_details)} chi tiết mượn")
        
        print("\n=== Hoàn thành tạo dữ liệu mẫu ===\n")
        
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        db.rollback()
    finally:
        db.close()


def display_books():
    """Hiển thị danh sách sách"""
    db = SessionLocal()
    
    try:
        books = db.query(Book).all()
        
        if not books:
            print("\n⚠️  Chưa có sách nào trong hệ thống!")
            return
        
        print("\n" + "=" * 100)
        print(f"{'ID':<5} {'ISBN':<15} {'Tên sách':<35} {'Tác giả':<20} {'NXB':<15} {'Năm':<6}")
        print("=" * 100)
        
        for book in books:
            # Lấy danh sách tác giả
            authors = ", ".join([author.full_name for author in book.authors]) if book.authors else "N/A"
            
            # Lấy nhà xuất bản
            publisher = book.publisher.publisher_name if book.publisher else "N/A"
            
            # Hiển thị thông tin sách
            print(f"{book.book_id:<5} {book.isbn or 'N/A':<15} {book.title[:33]:<35} {authors[:18]:<20} {publisher[:13]:<15} {book.publication_year or 'N/A':<6}")
        
        print("=" * 100)
        print(f"Tổng số: {len(books)} đầu sách\n")
        
    finally:
        db.close()


def display_statistics():
    """Hiển thị thống kê hệ thống"""
    db = SessionLocal()
    
    try:
        print("\n=== THỐNG KÊ HỆ THỐNG ===")
        print(f"Tổng số độc giả: {db.query(User).count()}")
        print(f"Tổng số nhân viên: {db.query(Employee).count()}")
        print(f"Tổng số đầu sách: {db.query(Book).count()}")
        print(f"Tổng số bản sao: {db.query(BookCopy).count()}")
        print(f"Tổng số phiếu mượn: {db.query(BorrowSlip).count()}")
        print(f"Tổng số phiếu phạt: {db.query(Fine).count()}")
        print(f"Sách đang được mượn: {db.query(BookCopy).filter(BookCopy.status == BookStatus.BORROWED).count()}")
        print("=" * 30 + "\n")
    finally:
        db.close()


def main():
    """Hàm main của ứng dụng"""
    print("\n" + "=" * 50)
    print("   HỆ THỐNG QUẢN LÝ THƯ VIỆN")
    print("=" * 50)
    
    while True:
        print("\n--- MENU CHÍNH ---")
        print("1. Khởi tạo database (tạo bảng)")
        print("2. Xóa database")
        print("3. Tạo dữ liệu mẫu")
        print("4. Hiển thị danh sách sách")
        print("5. Hiển thị thống kê")
        print("0. Thoát")
        
        choice = input("\nNhập lựa chọn: ").strip()
        
        if choice == "1":
            print("\n⏳ Đang khởi tạo database...")
            init_db()
            
        elif choice == "2":
            confirm = input("⚠️  Bạn có chắc muốn xóa toàn bộ database? (yes/no): ").strip().lower()
            if confirm == "yes":
                drop_db()
            else:
                print("Đã hủy thao tác")
                
        elif choice == "3":
            create_sample_data()
            
        elif choice == "4":
            display_books()
            
        elif choice == "5":
            display_statistics()
            
        elif choice == "0":
            print("\n👋 Tạm biệt! Hẹn gặp lại.")
            break
            
        else:
            print("❌ Lựa chọn không hợp lệ!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Tạm biệt! Hẹn gặp lại.")
        sys.exit(0)
