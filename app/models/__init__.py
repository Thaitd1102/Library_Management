"""
Models package
Import tất cả các models để sử dụng trong ứng dụng
"""
from app.database import Base

# Import các models theo thứ tự phụ thuộc
from .user import User, CardStatus
from .employee import Employee, EmployeeRole
from .publisher import Publisher
from .category import Category
from .author import Author, book_authors
from .book import Book
from .book_copy import BookCopy, BookStatus, BookCondition
from .book_review import BookReview
from .borrow_slip import BorrowSlip, BorrowSlipStatus
from .borrow_detail import BorrowDetail, DetailStatus
from .fine import Fine, FineStatus

__all__ = [
    # Base
    'Base',
    
    # User related
    'User',
    'CardStatus',
    
    # Employee
    'Employee',
    'EmployeeRole',
    
    # Book related
    'Book',
    'BookCopy',
    'BookStatus',
    'BookCondition',
    'BookReview',
    'Author',
    'Category',
    'Publisher',
    'book_authors',
    
    # Borrow related
    'BorrowSlip',
    'BorrowSlipStatus',
    'BorrowDetail',
    'DetailStatus',
    
    # Fine
    'Fine',
    'FineStatus',
]
