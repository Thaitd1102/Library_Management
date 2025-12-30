"""
BorrowDetail Model - Chi tiết mượn
"""
from sqlalchemy import Column, Integer, Date, String, Enum, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class DetailStatus(enum.Enum):
    """Trạng thái chi tiết mượn"""
    BORROWED = "borrowed"
    RETURNED = "returned"
    OVERDUE = "overdue"
    LOST = "lost"


class BorrowDetail(Base):
    """Model cho bảng BORROW_DETAIL (Chi tiết mượn)"""
    __tablename__ = "borrow_details"
    
    # Primary Key
    detail_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID chi tiết mượn")
    
    # Attributes
    actual_return_date = Column(Date, comment="Ngày trả thực tế")
    condition_borrowed = Column(String(50), comment="Tình trạng khi mượn")
    condition_returned = Column(String(50), comment="Tình trạng khi trả")
    is_lost = Column(Boolean, default=False, comment="Sách bị mất")
    return_notes = Column(Text, comment="Ghi chú khi trả")
    status = Column(
        Enum(DetailStatus), 
        default=DetailStatus.BORROWED, 
        nullable=False,
        comment="Trạng thái"
    )
    
    # Foreign Keys
    slip_id = Column(Integer, ForeignKey('borrow_slips.slip_id'), nullable=False, comment="ID phiếu mượn")
    copy_id = Column(Integer, ForeignKey('book_copies.copy_id'), nullable=False, comment="ID bản sao sách")
    
    # Relationships
    borrow_slip = relationship("BorrowSlip", back_populates="borrow_details")
    book_copy = relationship("BookCopy", back_populates="borrow_details")
    
    def __repr__(self):
        return f"<BorrowDetail(detail_id={self.detail_id}, slip_id={self.slip_id}, copy_id={self.copy_id})>"
