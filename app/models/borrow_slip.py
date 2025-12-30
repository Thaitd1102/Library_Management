"""
BorrowSlip Model - Phiếu mượn
"""
from sqlalchemy import Column, Integer, String, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class BorrowSlipStatus(enum.Enum):
    """Trạng thái phiếu mượn"""
    PENDING = "pending"       # Chờ duyệt
    BORROWED = "borrowed"     # Đang mượn (đã duyệt)
    RETURNED = "returned"     # Đã trả
    CANCELLED = "cancelled"   # Đã hủy
    ACTIVE = "active"         # Deprecated - keep for backward compatibility
    COMPLETED = "completed"   # Deprecated
    OVERDUE = "overdue"       # Deprecated
    
    def __str__(self):
        return self.value


class BorrowSlip(Base):
    """Model cho bảng BORROW_SLIP (Phiếu mượn)"""
    __tablename__ = "borrow_slips"
    
    # Primary Key
    slip_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID phiếu mượn")
    
    # Attributes
    slip_code = Column(String(20), unique=True, nullable=False, comment="Mã phiếu mượn")
    borrow_date = Column(DateTime, nullable=False, comment="Ngày mượn")
    due_date = Column(DateTime, nullable=False, comment="Ngày hẹn trả")
    return_date = Column(DateTime, comment="Ngày trả thực tế")
    notes = Column(String(500), comment="Ghi chú (lý do từ chối, ghi chú khác)")
    status = Column(
        Enum(BorrowSlipStatus, values_callable=lambda obj: [e.value for e in obj]), 
        default=BorrowSlipStatus.PENDING, 
        nullable=False,
        comment="Trạng thái phiếu"
    )
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey('users.user_id'), nullable=False, comment="ID độc giả")
    employee_id = Column(Integer, ForeignKey('employees.employee_id'), comment="ID nhân viên xử lý")
    
    # Relationships
    user = relationship("User", back_populates="borrow_slips", foreign_keys=[user_id])
    employee = relationship("Employee", back_populates="processed_slips", foreign_keys=[employee_id])
    borrow_details = relationship("BorrowDetail", back_populates="borrow_slip", cascade="all, delete-orphan")
    fine = relationship("Fine", back_populates="borrow_slip", uselist=False)
    
    def __repr__(self):
        return f"<BorrowSlip(slip_id={self.slip_id}, slip_code='{self.slip_code}', status='{self.status}')>"
