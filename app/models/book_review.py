"""
Book Review Model - Đánh giá sách
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class BookReview(Base):
    """Model cho bảng BOOK_REVIEWS (Đánh giá sách)"""
    __tablename__ = "book_reviews"
    
    # Primary Key
    review_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID đánh giá")
    
    # Foreign Keys
    book_id = Column(Integer, ForeignKey('books.book_id'), nullable=False, comment="ID sách")
    user_id = Column(Integer, ForeignKey('users.user_id'), nullable=False, comment="ID người dùng")
    borrow_detail_id = Column(Integer, ForeignKey('borrow_details.detail_id'), nullable=True, comment="ID chi tiết mượn")
    
    # Attributes
    rating = Column(Integer, nullable=False, comment="Điểm đánh giá (1-5 sao)")
    feedback = Column(Text, nullable=True, comment="Nhận xét văn bản")
    created_at = Column(DateTime, default=datetime.now, comment="Ngày tạo đánh giá")
    
    # Relationships
    book = relationship("Book", backref="reviews")
    user = relationship("User", backref="reviews")
    borrow_detail = relationship("BorrowDetail", backref="review", uselist=False)
    
    def __repr__(self):
        return f"<BookReview(review_id={self.review_id}, book_id={self.book_id}, rating={self.rating})>"
