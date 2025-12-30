"""
Employee Model - Nhân viên
"""
from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship
from app.database import Base
from werkzeug.security import generate_password_hash, check_password_hash
import enum


class EmployeeRole(enum.Enum):
    """Vai trò nhân viên"""
    ADMIN = "admin"
    MANAGER = "manager"  # Quản lý - quản lý sách, thể loại, tác giả
    LIBRARIAN = "librarian"  # Thủ thư - quản lý phiếu mượn/trả


class Employee(Base):
    """Model cho bảng EMPLOYEE (Nhân viên)"""
    __tablename__ = "employees"
    
    # Primary Key
    employee_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID nhân viên")
    
    # Attributes
    employee_code = Column(String(20), unique=True, nullable=False, comment="Mã nhân viên")
    full_name = Column(String(100), nullable=False, comment="Họ và tên")
    position = Column(String(50), comment="Vị trí công việc")
    email = Column(String(100), comment="Email")
    username = Column(String(50), unique=True, nullable=False, comment="Tên đăng nhập")
    phone = Column(String(15), unique=True, comment="Số điện thoại")
    password_hash = Column(String(255), nullable=False, comment="Mật khẩu đã hash")
    role = Column(Enum(EmployeeRole), default=EmployeeRole.LIBRARIAN, nullable=False, comment="Vai trò")
    
    # Relationships
    processed_slips = relationship("BorrowSlip", back_populates="employee", foreign_keys="[BorrowSlip.employee_id]")
    issued_fines = relationship("Fine", back_populates="employee")
    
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
        return True
    
    @property
    def is_anonymous(self):
        return False
    
    def get_id(self):
        return f"employee_{self.employee_id}"
    
    def __repr__(self):
        return f"<Employee(employee_id={self.employee_id}, employee_code='{self.employee_code}', full_name='{self.full_name}')>"
