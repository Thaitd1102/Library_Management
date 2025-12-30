"""
REST API với JWT Authentication
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database import SessionLocal
from app.models import User, Employee, Book, Category, Author, Publisher, BookCopy
from app.models import BorrowSlip, BorrowDetail, Fine
from app.models import EmployeeRole, CardStatus, BookStatus, BorrowSlipStatus
from web.auth import admin_required, manager_required, librarian_required, employee_required

# Tạo Blueprint cho API
api = Blueprint('api', __name__, url_prefix='/api')


def get_db():
    """Lấy database session"""
    db = SessionLocal()
    try:
        return db
    except Exception as e:
        db.close()
        raise


# ==================== AUTHENTICATION ====================

@api.route('/login', methods=['POST'])
def login():
    """
    Đăng nhập và trả về JWT token
    Body: {
        "phone": "0374888274",
        "password": "123456",
        "user_type": "employee" hoặc "user"
    }
    """
    data = request.get_json()
    
    phone = data.get('phone', '').strip()
    password = data.get('password', '').strip()
    user_type = data.get('user_type', 'user')
    
    if not phone or not password:
        return jsonify({
            'success': False,
            'message': 'Vui lòng nhập đầy đủ thông tin!'
        }), 400
    
    db = get_db()
    try:
        if user_type == 'employee':
            # Đăng nhập nhân viên
            user = db.query(Employee).filter(Employee.phone == phone).first()
        else:
            # Đăng nhập độc giả
            user = db.query(User).filter(User.phone == phone).first()
        
        if not user or not user.check_password(password):
            return jsonify({
                'success': False,
                'message': 'Số điện thoại hoặc mật khẩu không đúng!'
            }), 401
        
        # Kiểm tra trạng thái (nếu là user)
        if isinstance(user, User) and user.card_status != CardStatus.ACTIVE:
            return jsonify({
                'success': False,
                'message': 'Thẻ của bạn đã bị khóa hoặc hết hạn!'
            }), 403
        
        # Tạo identity và additional claims
        if isinstance(user, Employee):
            identity = f'employee_{user.employee_id}'
            additional_claims = {
                'user_type': 'employee',
                'role': user.role.value,
                'full_name': user.full_name,
                'employee_id': user.employee_id
            }
        else:
            identity = f'user_{user.user_id}'
            additional_claims = {
                'user_type': 'user',
                'role': 'user',
                'full_name': user.full_name,
                'user_id': user.user_id,
                'card_number': user.card_number
            }
        
        # Tạo tokens
        access_token = create_access_token(
            identity=identity,
            additional_claims=additional_claims
        )
        refresh_token = create_refresh_token(identity=identity)
        
        return jsonify({
            'success': True,
            'message': f'Đăng nhập thành công! Chào mừng {user.full_name}',
            'data': {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user_type': additional_claims['user_type'],
                'role': additional_claims['role'],
                'full_name': user.full_name
            }
        }), 200
        
    finally:
        db.close()


@api.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Làm mới access token bằng refresh token"""
    identity = get_jwt_identity()
    claims = get_jwt()
    
    # Tạo access token mới với cùng claims
    additional_claims = {
        'user_type': claims.get('user_type'),
        'role': claims.get('role'),
        'full_name': claims.get('full_name')
    }
    
    if claims.get('user_type') == 'employee':
        additional_claims['employee_id'] = claims.get('employee_id')
    else:
        additional_claims['user_id'] = claims.get('user_id')
        additional_claims['card_number'] = claims.get('card_number')
    
    access_token = create_access_token(
        identity=identity,
        additional_claims=additional_claims
    )
    
    return jsonify({
        'success': True,
        'data': {
            'access_token': access_token
        }
    }), 200


@api.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Lấy thông tin user hiện tại"""
    claims = get_jwt()
    
    return jsonify({
        'success': True,
        'data': {
            'user_type': claims.get('user_type'),
            'role': claims.get('role'),
            'full_name': claims.get('full_name'),
            'user_id': claims.get('user_id') or claims.get('employee_id')
        }
    }), 200


# ==================== ADMIN ROUTES ====================

@api.route('/admin/employees', methods=['GET'])
@admin_required
def get_employees():
    """Lấy danh sách nhân viên (chỉ Admin)"""
    db = get_db()
    try:
        employees = db.query(Employee).all()
        
        return jsonify({
            'success': True,
            'data': [{
                'employee_id': emp.employee_id,
                'full_name': emp.full_name,
                'phone': emp.phone,
                'email': emp.email,
                'role': emp.role.value,
                'username': emp.username
            } for emp in employees]
        }), 200
        
    finally:
        db.close()


@api.route('/admin/employees', methods=['POST'])
@admin_required
def create_employee():
    """Tạo nhân viên mới (chỉ Admin)"""
    data = request.get_json()
    
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    role = data.get('role', 'librarian').strip()
    
    if not all([full_name, phone, username, password, role]):
        return jsonify({
            'success': False,
            'message': 'Vui lòng nhập đầy đủ thông tin bắt buộc!'
        }), 400
    
    if role not in ['admin', 'manager', 'librarian']:
        return jsonify({
            'success': False,
            'message': 'Vai trò không hợp lệ!'
        }), 400
    
    db = get_db()
    try:
        # Kiểm tra trùng
        if db.query(Employee).filter(Employee.phone == phone).first():
            return jsonify({
                'success': False,
                'message': 'Số điện thoại đã tồn tại!'
            }), 400
        
        if db.query(Employee).filter(Employee.username == username).first():
            return jsonify({
                'success': False,
                'message': 'Username đã tồn tại!'
            }), 400
        
        # Tạo nhân viên mới
        new_employee = Employee(
            full_name=full_name,
            phone=phone,
            email=email if email else None,
            username=username,
            role=EmployeeRole[role.upper()]
        )
        new_employee.set_password(password)
        
        db.add(new_employee)
        db.commit()
        
        return jsonify({
            'success': True,
            'message': f'Tạo nhân viên {full_name} thành công!',
            'data': {
                'employee_id': new_employee.employee_id,
                'full_name': new_employee.full_name,
                'role': new_employee.role.value
            }
        }), 201
        
    except Exception as e:
        db.rollback()
        return jsonify({
            'success': False,
            'message': f'Lỗi: {str(e)}'
        }), 500
    finally:
        db.close()


# ==================== MANAGER ROUTES (Quản lý sách, thể loại, tác giả) ====================

@api.route('/books', methods=['GET'])
@employee_required
def get_books():
    """Lấy danh sách sách"""
    db = get_db()
    try:
        books = db.query(Book).all()
        
        return jsonify({
            'success': True,
            'data': [{
                'book_id': book.book_id,
                'title': book.title,
                'description': book.description,
                'publication_year': book.publication_year,
                'category': book.category.category_name if book.category else None,
                'publisher': book.publisher.publisher_name if book.publisher else None,
                'authors': [author.author_name for author in book.authors]
            } for book in books]
        }), 200
        
    finally:
        db.close()


@api.route('/books', methods=['POST'])
@manager_required
def create_book():
    """Tạo sách mới (Manager hoặc Admin)"""
    data = request.get_json()
    
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    publication_year = data.get('publication_year')
    category_id = data.get('category_id')
    publisher_id = data.get('publisher_id')
    
    if not title:
        return jsonify({
            'success': False,
            'message': 'Vui lòng nhập tên sách!'
        }), 400
    
    db = get_db()
    try:
        new_book = Book(
            title=title,
            description=description if description else None,
            publication_year=publication_year,
            category_id=category_id,
            publisher_id=publisher_id
        )
        
        db.add(new_book)
        db.commit()
        
        return jsonify({
            'success': True,
            'message': f'Tạo sách "{title}" thành công!',
            'data': {
                'book_id': new_book.book_id,
                'title': new_book.title
            }
        }), 201
        
    except Exception as e:
        db.rollback()
        return jsonify({
            'success': False,
            'message': f'Lỗi: {str(e)}'
        }), 500
    finally:
        db.close()


@api.route('/categories', methods=['GET'])
@employee_required
def get_categories():
    """Lấy danh sách thể loại"""
    db = get_db()
    try:
        categories = db.query(Category).all()
        
        return jsonify({
            'success': True,
            'data': [{
                'category_id': cat.category_id,
                'category_name': cat.category_name,
                'description': cat.description
            } for cat in categories]
        }), 200
        
    finally:
        db.close()


@api.route('/categories', methods=['POST'])
@manager_required
def create_category():
    """Tạo thể loại mới (Manager hoặc Admin)"""
    data = request.get_json()
    
    category_name = data.get('category_name', '').strip()
    description = data.get('description', '').strip()
    
    if not category_name:
        return jsonify({
            'success': False,
            'message': 'Vui lòng nhập tên thể loại!'
        }), 400
    
    db = get_db()
    try:
        new_category = Category(
            category_name=category_name,
            description=description if description else None
        )
        
        db.add(new_category)
        db.commit()
        
        return jsonify({
            'success': True,
            'message': f'Tạo thể loại "{category_name}" thành công!',
            'data': {
                'category_id': new_category.category_id,
                'category_name': new_category.category_name
            }
        }), 201
        
    except Exception as e:
        db.rollback()
        return jsonify({
            'success': False,
            'message': f'Lỗi: {str(e)}'
        }), 500
    finally:
        db.close()


# ==================== LIBRARIAN ROUTES (Quản lý phiếu mượn/trả) ====================

@api.route('/borrow-slips', methods=['GET'])
@librarian_required
def get_borrow_slips():
    """Lấy danh sách phiếu mượn (Librarian hoặc Admin)"""
    db = get_db()
    try:
        slips = db.query(BorrowSlip).all()
        
        return jsonify({
            'success': True,
            'data': [{
                'slip_id': slip.slip_id,
                'user': slip.user.full_name if slip.user else None,
                'employee': slip.employee.full_name if slip.employee else None,
                'borrow_date': slip.borrow_date.strftime('%Y-%m-%d') if slip.borrow_date else None,
                'due_date': slip.due_date.strftime('%Y-%m-%d') if slip.due_date else None,
                'return_date': slip.return_date.strftime('%Y-%m-%d') if slip.return_date else None,
                'status': slip.status.value if slip.status else None
            } for slip in slips]
        }), 200
        
    finally:
        db.close()


@api.route('/borrow-slips', methods=['POST'])
@librarian_required
def create_borrow_slip():
    """Tạo phiếu mượn mới (Librarian hoặc Admin)"""
    data = request.get_json()
    claims = get_jwt()
    
    user_id = data.get('user_id')
    book_copy_ids = data.get('book_copy_ids', [])  # Danh sách ID bản sao sách
    
    if not user_id or not book_copy_ids:
        return jsonify({
            'success': False,
            'message': 'Vui lòng chọn độc giả và sách cần mượn!'
        }), 400
    
    db = get_db()
    try:
        # Lấy employee_id từ JWT claims
        employee_id = claims.get('employee_id')
        
        # Tạo phiếu mượn
        from datetime import date, timedelta
        
        new_slip = BorrowSlip(
            user_id=user_id,
            employee_id=employee_id,
            borrow_date=date.today(),
            due_date=date.today() + timedelta(days=14),  # 14 ngày mượn
            status=BorrowSlipStatus.BORROWED
        )
        
        db.add(new_slip)
        db.flush()  # Để lấy slip_id
        
        # Thêm chi tiết mượn
        for copy_id in book_copy_ids:
            detail = BorrowDetail(
                slip_id=new_slip.slip_id,
                copy_id=copy_id
            )
            db.add(detail)
            
            # Cập nhật trạng thái bản sao
            book_copy = db.query(BookCopy).filter(BookCopy.copy_id == copy_id).first()
            if book_copy:
                book_copy.status = BookStatus.BORROWED
        
        db.commit()
        
        return jsonify({
            'success': True,
            'message': f'Tạo phiếu mượn thành công!',
            'data': {
                'slip_id': new_slip.slip_id,
                'borrow_date': new_slip.borrow_date.strftime('%Y-%m-%d'),
                'due_date': new_slip.due_date.strftime('%Y-%m-%d')
            }
        }), 201
        
    except Exception as e:
        db.rollback()
        return jsonify({
            'success': False,
            'message': f'Lỗi: {str(e)}'
        }), 500
    finally:
        db.close()
