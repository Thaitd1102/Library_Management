"""
Fine Model - Phiếu phạt
"""
from sqlalchemy import Column, Integer, String, Date, Numeric, Text, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class FineStatus(enum.Enum):
    """Trạng thái phiếu phạt"""
    UNPAID = "unpaid"
    PAID = "paid"
    WAIVED = "waived"
    PARTIAL = "partial"


class Fine(Base):
    """Model cho bảng FINE (Phiếu phạt)"""
    __tablename__ = "fines"
    
    # Primary Key
    fine_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID phiếu phạt")
    
    # Attributes
    fine_code = Column(String(20), unique=True, nullable=False, comment="Mã phiếu phạt")
    amount = Column(Numeric(10, 2), nullable=False, comment="Số tiền phạt")
    reason = Column(Text, comment="Lý do phạt")
    issue_date = Column(Date, nullable=False, comment="Ngày lập phiếu")
    status = Column(
        Enum(FineStatus), 
        default=FineStatus.UNPAID, 
        nullable=False,
        comment="Trạng thái"
    )
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey('users.user_id'), nullable=False, comment="ID độc giả")
    employee_id = Column(Integer, ForeignKey('employees.employee_id'), comment="ID nhân viên lập phiếu")
    slip_id = Column(Integer, ForeignKey('borrow_slips.slip_id'), comment="ID phiếu mượn liên quan")
    
    # Relationships
    user = relationship("User", back_populates="fines")
    employee = relationship("Employee", back_populates="issued_fines")
    borrow_slip = relationship("BorrowSlip", back_populates="fine")
    
    def __repr__(self):
        return f"<Fine(fine_id={self.fine_id}, fine_code='{self.fine_code}', amount={self.amount})>"
