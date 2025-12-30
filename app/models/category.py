"""
Category Model - Thể loại
"""
from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


class Category(Base):
    """Model cho bảng CATEGORY (Thể loại)"""
    __tablename__ = "categories"
    
    # Primary Key
    category_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID thể loại")
    
    # Attributes
    category_code = Column(String(20), unique=True, nullable=False, comment="Mã thể loại")
    category_name = Column(String(100), nullable=False, comment="Tên thể loại")
    description = Column(Text, comment="Mô tả")
    
    # Relationships
    books = relationship("Book", back_populates="category")
    
    def __repr__(self):
        return f"<Category(category_id={self.category_id}, category_code='{self.category_code}', category_name='{self.category_name}')>"
