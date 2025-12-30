"""
Book Model - Đầu sách
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Book(Base):
    """Model cho bảng BOOK (Đầu sách)"""
    __tablename__ = "books"
    
    # Primary Key
    book_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID đầu sách")
    
    # Attributes
    isbn = Column(String(20), unique=True, comment="Mã ISBN")
    title = Column(String(255), nullable=False, comment="Tên sách")
    publication_year = Column(Integer, comment="Năm xuất bản")
    language = Column(String(50), comment="Ngôn ngữ")
    pages = Column(Integer, comment="Số trang")
    description = Column(Text, comment="Mô tả")
    image = Column(String(255), comment="Đường dẫn ảnh bìa")
    price = Column(Integer, comment="Giá sách (VNĐ) - dùng để tính phạt mất sách")
    
    # Foreign Keys
    category_id = Column(Integer, ForeignKey('categories.category_id'), comment="ID thể loại")
    publisher_id = Column(Integer, ForeignKey('publishers.publisher_id'), comment="ID nhà xuất bản")
    
    # Relationships
    category = relationship("Category", back_populates="books")
    publisher = relationship("Publisher", back_populates="books")
    authors = relationship("Author", secondary="book_authors", back_populates="books")
    book_copies = relationship("BookCopy", back_populates="book")
    
    def __repr__(self):
        return f"<Book(book_id={self.book_id}, isbn='{self.isbn}', title='{self.title}')>"
