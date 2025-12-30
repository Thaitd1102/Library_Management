"""
User Model - Độc giả
"""
from sqlalchemy import Column, Integer, String, Enum, Date
from sqlalchemy.orm import relationship
from app.database import Base
from werkzeug.security import generate_password_hash, check_password_hash
import enum


class CardStatus(enum.Enum):
    """Trạng thái thẻ độc giả"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    EXPIRED = "expired"


class User(Base):
    """Model cho bảng USER (Độc giả)"""
    __tablename__ = "users"
    
    # Primary Key
    user_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID độc giả")
    
    # Attributes
    card_number = Column(String(20), unique=True, nullable=False, comment="Số thẻ độc giả")
    full_name = Column(String(100), nullable=False, comment="Họ và tên")
    phone = Column(String(15), unique=True, comment="Số điện thoại")
    email = Column(String(100), comment="Email")
    address = Column(String(255), comment="Địa chỉ")
    password_hash = Column(String(255), nullable=False, comment="Mật khẩu đã hash")
    card_status = Column(
        Enum(CardStatus), 
        default=CardStatus.INACTIVE, 
        nullable=False,
        comment="Trạng thái thẻ"
    )
    card_issue_date = Column(Date, comment="Ngày cấp thẻ")
    card_expiry_date = Column(Date, comment="Ngày hết hạn thẻ")
    
    # Relationships
    borrow_slips = relationship("BorrowSlip", back_populates="user", foreign_keys="[BorrowSlip.user_id]")
    fines = relationship("Fine", back_populates="user")
    
    def set_password(self, password):
        """Hash và lưu mật khẩu"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Kiểm tra mật khẩu"""
        return check_password_hash(self.password_hash, password)
    
    @property
    def is_authenticated(self):
        return True
    
    @property
    def is_active(self):
        """User luôn active để có thể đăng nhập, card_status chỉ ảnh hưởng đến khả năng mượn sách"""
        return True
    
    @property
    def is_anonymous(self):
        return False
    
    def get_id(self):
        return f"user_{self.user_id}"
    
    def __repr__(self):
        return f"<User(user_id={self.user_id}, card_number='{self.card_number}', full_name='{self.full_name}')>"
