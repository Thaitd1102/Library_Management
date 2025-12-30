"""
Publisher Model - Nhà xuất bản
"""
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


class Publisher(Base):
    """Model cho bảng PUBLISHER (Nhà xuất bản)"""
    __tablename__ = "publishers"
    
    # Primary Key
    publisher_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID nhà xuất bản")
    
    # Attributes
    publisher_name = Column(String(200), nullable=False, comment="Tên nhà xuất bản")
    country = Column(String(100), comment="Quốc gia")
    address = Column(String(255), comment="Địa chỉ")
    phone = Column(String(15), comment="Số điện thoại")
    
    # Relationships
    books = relationship("Book", back_populates="publisher")
    
    def __repr__(self):
        return f"<Publisher(publisher_id={self.publisher_id}, publisher_name='{self.publisher_name}')>"
