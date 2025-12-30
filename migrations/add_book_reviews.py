"""
Migration: Add book_reviews table
Tạo bảng book_reviews để lưu đánh giá của độc giả về sách
"""
from sqlalchemy import text
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database import SessionLocal

def migrate():
    """Tạo bảng book_reviews"""
    db = SessionLocal()
    try:
        # Kiểm tra xem bảng đã tồn tại chưa
        check_query = text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_name='book_reviews'
        """)
        
        result = db.execute(check_query).fetchone()
        
        if result:
            print("Bảng 'book_reviews' đã tồn tại!")
            return
        
        # Tạo bảng book_reviews (PostgreSQL syntax)
        create_table_sql = text("""
            CREATE TABLE book_reviews (
                review_id SERIAL PRIMARY KEY,
                book_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                borrow_detail_id INTEGER,
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                feedback TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (book_id) REFERENCES books(book_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (borrow_detail_id) REFERENCES borrow_details(detail_id)
            )
        """)
        
        db.execute(create_table_sql)
        
        # Tạo indexes
        index_sqls = [
            text("CREATE INDEX idx_book_reviews_book_id ON book_reviews(book_id)"),
            text("CREATE INDEX idx_book_reviews_user_id ON book_reviews(user_id)"),
            text("CREATE INDEX idx_book_reviews_rating ON book_reviews(rating)")
        ]
        
        for index_sql in index_sqls:
            db.execute(index_sql)
        
        db.commit()
        print("✓ Đã tạo bảng 'book_reviews' thành công!")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Lỗi khi migration: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    print("Bắt đầu migration: Thêm bảng book_reviews...")
    migrate()
