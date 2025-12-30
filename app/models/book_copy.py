"""
BookCopy Model - Bản sao sách
"""
from sqlalchemy import Column, Integer, String, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class BookStatus(enum.Enum):
    """Trạng thái bản sao sách"""
    AVAILABLE = "available"
    BORROWED = "borrowed"
    RESERVED = "reserved"
    MAINTENANCE = "maintenance"
    LOST = "lost"


class BookCondition(enum.Enum):
    """Tình trạng bản sao sách"""
    NEW = "new"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    DAMAGED = "damaged"


class BookCopy(Base):
    """Model cho bảng BOOK_COPY (Bản sao sách)"""
    __tablename__ = "book_copies"
    
    # Primary Key
    copy_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID bản sao")
    
    # Attributes
    barcode = Column(String(50), unique=True, nullable=False, comment="Mã vạch")
    status = Column(
        Enum(BookStatus, values_callable=lambda obj: [e.value for e in obj]), 
        default=BookStatus.AVAILABLE, 
        nullable=False,
        comment="Trạng thái"
    )
    location = Column(String(100), comment="Vị trí trong thư viện")
    condition = Column(
        Enum(BookCondition, values_callable=lambda obj: [e.value for e in obj]), 
        default=BookCondition.NEW,
        comment="Tình trạng sách"
    )
    purchase_date = Column(Date, comment="Ngày mua")
    
    # Foreign Keys
    book_id = Column(Integer, ForeignKey('books.book_id'), nullable=False, comment="ID đầu sách")
    
    # Relationships
    book = relationship("Book", back_populates="book_copies")
    borrow_details = relationship("BorrowDetail", back_populates="book_copy")
    
    def __repr__(self):
        return f"<BookCopy(copy_id={self.copy_id}, barcode='{self.barcode}', status='{self.status}')>"
