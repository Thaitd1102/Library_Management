"""
Author Model - Tác giả
"""
from sqlalchemy import Column, Integer, String, Date, Text, Table, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Author(Base):
    """Model cho bảng AUTHOR (Tác giả)"""
    __tablename__ = "authors"
    
    # Primary Key
    author_id = Column(Integer, primary_key=True, autoincrement=True, comment="ID tác giả")
    
    # Attributes
    full_name = Column(String(100), nullable=False, comment="Họ và tên")
    date_of_birth = Column(Date, comment="Ngày sinh")
    nationality = Column(String(50), comment="Quốc tịch")
    biography = Column(Text, comment="Tiểu sử")
    
    # Relationships (Many-to-Many với Book)
    books = relationship("Book", secondary="book_authors", back_populates="authors")
    
    def __repr__(self):
        return f"<Author(author_id={self.author_id}, full_name='{self.full_name}')>"


# Bảng trung gian cho quan hệ Many-to-Many giữa Book và Author
book_authors = Table(
    'book_authors',
    Base.metadata,
    Column('book_id', Integer, ForeignKey('books.book_id'), primary_key=True),
    Column('author_id', Integer, ForeignKey('authors.author_id'), primary_key=True)
)
