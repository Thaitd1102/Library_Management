"""
Flask Web Application - Hệ thống quản lý thư viện
"""
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_jwt_extended import JWTManager
from functools import wraps
from sqlalchemy import func
from werkzeug.utils import secure_filename
import barcode
from barcode.writer import ImageWriter
import sys
import os

# Thêm thư mục gốc vào path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database import SessionLocal, init_db
from app.models import (
    User, Employee, Publisher, Category, Author, 
    Book, BookCopy, BorrowSlip, BorrowDetail, Fine,
    CardStatus, BookStatus, BookCondition, BorrowSlipStatus, FineStatus, EmployeeRole
)
from config.settings import get_config
from datetime import date, timedelta, datetime
import random
import string

# Helper function
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_barcode(barcode_text):
    """Tạo barcode và lưu thành file PNG"""
    try:
        # Sử dụng Code128 (chuẩn phổ biến, quét được bằng máy quét barcode)
        code128 = barcode.get_barcode_class('code128')
        barcode_instance = code128(barcode_text, writer=ImageWriter())
        
        # Lưu file (tự động thêm .png)
        filename = barcode_instance.save(
            os.path.join(app.config['BARCODE_FOLDER'], barcode_text),
            options={
                'module_width': 0.3,
                'module_height': 10,
                'font_size': 10,
                'text_distance': 3,
                'quiet_zone': 2
            }
        )
        return True
    except Exception as e:
        print(f"Lỗi tạo barcode: {e}")
        return False

# Khởi tạo Flask app
app = Flask(__name__)
config = get_config()
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['JWT_SECRET_KEY'] = config.JWT_SECRET_KEY
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads', 'books')
app.config['BARCODE_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'barcodes')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(seconds=config.JWT_ACCESS_TOKEN_EXPIRES)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(seconds=config.JWT_REFRESH_TOKEN_EXPIRES)

# Khởi tạo JWT
jwt = JWTManager(app)

# Cấu hình Flask-Login (giữ lại cho web interface)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Vui lòng đăng nhập để truy cập trang này.'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id):
    """Load user từ database"""
    db = SessionLocal()
    try:
        if user_id.startswith('employee_'):
            emp_id = int(user_id.split('_')[1])
            user = db.query(Employee).filter(Employee.employee_id == emp_id).first()
        elif user_id.startswith('user_'):
            u_id = int(user_id.split('_')[1])
            user = db.query(User).filter(User.user_id == u_id).first()
        else:
            return None
        
        if user:
            db.expunge(user)  # Detach object khỏi session để có thể dùng sau khi close
        return user
    finally:
        db.close()


# Decorators cho phân quyền
def admin_required(f):
    """Chỉ admin mới truy cập được"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Vui lòng đăng nhập!', 'warning')
            return redirect(url_for('login'))
        if not isinstance(current_user, Employee) or current_user.role != EmployeeRole.ADMIN:
            flash('Bạn không có quyền truy cập trang này!', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


def employee_required(f):
    """Chỉ nhân viên và admin mới truy cập được"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Vui lòng đăng nhập!', 'warning')
            return redirect(url_for('login'))
        if not isinstance(current_user, Employee):
            flash('Chỉ nhân viên mới có quyền truy cập!', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


def manager_required(f):
    """Chỉ Quản lý và Admin mới truy cập được"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Vui lòng đăng nhập!', 'warning')
            return redirect(url_for('login'))
        if not isinstance(current_user, Employee):
            flash('Chỉ nhân viên mới có quyền truy cập!', 'danger')
            return redirect(url_for('index'))
        if current_user.role not in [EmployeeRole.ADMIN, EmployeeRole.MANAGER]:
            flash('Bạn không có quyền truy cập! Chỉ Quản lý mới được phép.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


def librarian_required(f):
    """Chỉ Thủ thư và Admin mới truy cập được"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Vui lòng đăng nhập!', 'warning')
            return redirect(url_for('login'))
        if not isinstance(current_user, Employee):
            flash('Chỉ nhân viên mới có quyền truy cập!', 'danger')
            return redirect(url_for('index'))
        if current_user.role not in [EmployeeRole.ADMIN, EmployeeRole.LIBRARIAN]:
            flash('Bạn không có quyền truy cập! Chỉ Thủ thư mới được phép.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


# Helper function để lấy database session
def get_db():
    db = SessionLocal()
    try:
        return db
    except:
        db.close()
        raise


# ==================== AUTHENTICATION ROUTES ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Đăng nhập"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '').strip()
        user_type = request.form.get('user_type', 'user')  # user hoặc employee
        
        if not phone or not password:
            flash('Vui lòng nhập đầy đủ thông tin!', 'danger')
            return render_template('auth/login.html')
        
        db = get_db()
        try:
            if user_type == 'employee':
                # Đăng nhập nhân viên/admin
                user = db.query(Employee).filter(Employee.phone == phone).first()
            else:
                # Đăng nhập độc giả
                user = db.query(User).filter(User.phone == phone).first()
            
            if user and user.check_password(password):
                login_user(user, remember=True)
                next_page = request.args.get('next')
                
                # Thông báo và phân luồng dựa trên role
                if isinstance(user, Employee):
                    if user.role == EmployeeRole.ADMIN:
                        flash(f'Chào mừng Admin {user.full_name}!', 'success')
                    else:
                        flash(f'Chào mừng nhân viên {user.full_name}!', 'success')
                    # Nhân viên vào trang quản lý
                    return redirect(next_page or url_for('index'))
                else:
                    # Độc giả vào trang home riêng (hiển thị sách ngay)
                    flash(f'Chào mừng {user.full_name}!', 'success')
                    return redirect(next_page or url_for('user_home'))
            else:
                flash('Số điện thoại hoặc mật khẩu không đúng!', 'danger')
        finally:
            db.close()
    
    return render_template('auth/login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Đăng ký độc giả"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        # Validation
        if not all([full_name, phone, password, confirm_password]):
            flash('Vui lòng nhập đầy đủ thông tin bắt buộc!', 'danger')
            return render_template('auth/register.html')
        
        if password != confirm_password:
            flash('Mật khẩu xác nhận không khớp!', 'danger')
            return render_template('auth/register.html')
        
        if len(password) < 6:
            flash('Mật khẩu phải có ít nhất 6 ký tự!', 'danger')
            return render_template('auth/register.html')
        
        db = get_db()
        try:
            # Kiểm tra số điện thoại đã tồn tại
            if db.query(User).filter(User.phone == phone).first():
                flash('Số điện thoại đã được đăng ký!', 'danger')
                return render_template('auth/register.html')
            
            # Tạo card_number tự động
            card_number = f"DG{random.randint(10000, 99999)}"
            while db.query(User).filter(User.card_number == card_number).first():
                card_number = f"DG{random.randint(10000, 99999)}"
            
            # Tạo user mới với thẻ INACTIVE
            new_user = User(
                card_number=card_number,
                full_name=full_name,
                phone=phone,
                email=email if email else None,
                address=address if address else None,
                card_status=CardStatus.INACTIVE  # Chờ kích hoạt
            )
            new_user.set_password(password)
            
            db.add(new_user)
            db.commit()
            
            flash(f'Đăng ký thành công! Số thẻ: {card_number}. Vui lòng đến thư viện để kích hoạt thẻ trước khi mượn sách.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            db.rollback()
            flash(f'Lỗi: {str(e)}', 'danger')
        finally:
            db.close()
    
    return render_template('auth/register.html')


@app.route('/logout')
@login_required
def logout():
    """Đăng xuất"""
    logout_user()
    flash('Đã đăng xuất thành công!', 'info')
    return redirect(url_for('login'))


# ==================== ADMIN ROUTES ====================

@app.route('/admin/employees')
@admin_required
def admin_employees():
    """Quản lý nhân viên (chỉ admin)"""
    db = get_db()
    try:
        employees = db.query(Employee).all()
        return render_template('admin/employees.html', employees=employees)
    finally:
        db.close()


@app.route('/admin/employee/create', methods=['GET', 'POST'])
@admin_required
def admin_create_employee():
    """Tạo nhân viên mới (chỉ admin)"""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        position = request.form.get('position', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', 'employee')
        
        if not all([full_name, phone, username, password]):
            flash('Vui lòng nhập đầy đủ thông tin bắt buộc!', 'danger')
            return render_template('admin/create_employee.html')
        
        db = get_db()
        try:
            # Kiểm tra username và phone đã tồn tại
            if db.query(Employee).filter(Employee.username == username).first():
                flash('Username đã tồn tại!', 'danger')
                return render_template('admin/create_employee.html')
            
            if db.query(Employee).filter(Employee.phone == phone).first():
                flash('Số điện thoại đã được sử dụng!', 'danger')
                return render_template('admin/create_employee.html')
            
            # Tạo employee_code
            employee_code = f"NV{random.randint(1000, 9999)}"
            while db.query(Employee).filter(Employee.employee_code == employee_code).first():
                employee_code = f"NV{random.randint(1000, 9999)}"
            
            # Tạo nhân viên mới
            new_employee = Employee(
                employee_code=employee_code,
                full_name=full_name,
                phone=phone,
                email=email if email else None,
                position=position if position else None,
                username=username,
                role=EmployeeRole.ADMIN if role == 'admin' else (EmployeeRole.MANAGER if role == 'manager' else EmployeeRole.LIBRARIAN)
            )
            new_employee.set_password(password)
            
            db.add(new_employee)
            db.commit()
            
            flash(f'Tạo nhân viên thành công! Mã NV: {employee_code}', 'success')
            return redirect(url_for('admin_employees'))
            
        except Exception as e:
            db.rollback()
            flash(f'Lỗi: {str(e)}', 'danger')
        finally:
            db.close()
    
    return render_template('admin/create_employee.html')


# ==================== MAIN ROUTES ====================

@app.route('/')
@login_required
def index():
    """Trang chủ - Phân luồng theo vai trò"""
    # Nếu là độc giả, chuyển đến user home
    if isinstance(current_user, User):
        return redirect(url_for('user_home'))
    
    # Nhân viên vào dashboard quản lý
    db = get_db()
    try:
        # Thống kê cơ bản
        stats = {
            'total_users': db.query(User).count(),
            'total_books': db.query(Book).count(),
            'total_copies': db.query(BookCopy).count(),
            'borrowed_books': db.query(BookCopy).filter(BookCopy.status == BookStatus.BORROWED).count(),
            'active_slips': db.query(BorrowSlip).filter(BorrowSlip.status == BorrowSlipStatus.BORROWED).count(),
            'total_fines': db.query(Fine).count(),
            'available_books': db.query(BookCopy).filter(BookCopy.status == BookStatus.AVAILABLE).count(),
        }
        
        # Thống kê theo thể loại
        categories_stats = db.query(
            Category.category_name,
            func.count(Book.book_id).label('count')
        ).join(Book).group_by(Category.category_name).all()
        
        # Thống kê trạng thái phiếu mượn
        slip_status_stats = db.query(
            BorrowSlip.status,
            func.count(BorrowSlip.slip_id).label('count')
        ).group_by(BorrowSlip.status).all()
        
        # Thống kê trạng thái sách
        book_status_stats = db.query(
            BookCopy.status,
            func.count(BookCopy.copy_id).label('count')
        ).group_by(BookCopy.status).all()
        
        # Top 5 sách được mượn nhiều nhất (Popular Books)
        popular_books = db.query(
            Book,
            func.count(BorrowDetail.detail_id).label('borrow_count')
        ).join(BookCopy, Book.book_id == BookCopy.book_id)\
         .join(BorrowDetail, BookCopy.copy_id == BorrowDetail.copy_id)\
         .group_by(Book.book_id)\
         .order_by(func.count(BorrowDetail.detail_id).desc())\
         .limit(5)\
         .all()
        
        return render_template('index.html', 
                             stats=stats,
                             categories_stats=categories_stats,
                             slip_status_stats=slip_status_stats,
                             book_status_stats=book_status_stats,
                             popular_books=popular_books)
    finally:
        db.close()


@app.route('/books')
@employee_required
def books():
    """Danh sách sách - Nhân viên"""
    db = get_db()
    try:
        search = request.args.get('search', '').strip()
        
        query = db.query(Book)
        if search:
            query = query.filter(Book.title.ilike(f'%{search}%'))
        
        books_list = query.all()
        return render_template('books.html', books=books_list, search=search)
    finally:
        db.close()


@app.route('/book/<int:book_id>')
@employee_required
def book_detail(book_id):
    """Chi tiết sách - Nhân viên"""
    db = get_db()
    try:
        book = db.query(Book).filter(Book.book_id == book_id).first()
        if not book:
            flash('Không tìm thấy sách!', 'danger')
            return redirect(url_for('books'))
        
        # Phân trang bản sao
        page = request.args.get('page', 1, type=int)
        per_page = 3  # 3 bản sao mỗi trang
        
        copies_query = db.query(BookCopy).filter(BookCopy.book_id == book_id)
        total_copies = copies_query.count()
        copies = copies_query.offset((page - 1) * per_page).limit(per_page).all()
        
        # Tính tổng số trang
        total_pages = (total_copies + per_page - 1) // per_page
        
        return render_template('book_detail.html', 
                             book=book, 
                             copies=copies,
                             page=page,
                             total_pages=total_pages,
                             total_copies=total_copies)
    finally:
        db.close()


@app.route('/book/create', methods=['GET', 'POST'])
@employee_required
def book_create():
    """Tạo sách mới - Nhân viên"""
    db = get_db()
    try:
        if request.method == 'POST':
            isbn = request.form.get('isbn', '').strip()
            title = request.form.get('title', '').strip()
            publication_year = request.form.get('publication_year', '').strip()
            language = request.form.get('language', '').strip()
            pages = request.form.get('pages', '').strip()
            price = request.form.get('price', '').strip()
            description = request.form.get('description', '').strip()
            category_id = request.form.get('category_id', '').strip()
            publisher_name = request.form.get('publisher_name', '').strip()
            author_ids = request.form.getlist('author_ids')
            quantity = request.form.get('quantity', '1').strip()
            
            if not title:
                flash('Vui lòng nhập tên sách!', 'danger')
                return redirect(url_for('book_create'))
            
            # Xử lý Publisher - tạo mới nếu chưa tồn tại
            publisher_id = None
            if publisher_name:
                publisher = db.query(Publisher).filter(Publisher.publisher_name == publisher_name).first()
                if not publisher:
                    publisher = Publisher(publisher_name=publisher_name)
                    db.add(publisher)
                    db.flush()
                publisher_id = publisher.publisher_id
            
            # Xử lý upload ảnh
            image_filename = None
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    # Tạo tên file unique
                    import uuid
                    ext = filename.rsplit('.', 1)[1].lower()
                    image_filename = f"{uuid.uuid4().hex}.{ext}"
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
            
            # Tạo sách mới
            new_book = Book(
                isbn=isbn if isbn else None,
                title=title,
                publication_year=int(publication_year) if publication_year else None,
                language=language if language else None,
                pages=int(pages) if pages else None,
                price=int(price) if price else None,
                description=description if description else None,
                category_id=int(category_id) if category_id else None,
                publisher_id=int(publisher_id) if publisher_id else None,
                image=image_filename
            )
            
            db.add(new_book)
            db.flush()
            
            # Thêm tác giả
            if author_ids:
                for author_id in author_ids:
                    author = db.query(Author).filter(Author.author_id == int(author_id)).first()
                    if author:
                        new_book.authors.append(author)
            
            # Tạo bản sao sách tự động
            quantity_int = int(quantity) if quantity else 1
            for i in range(quantity_int):
                # Tạo barcode tự động
                barcode_text = f"BC{new_book.book_id:04d}{i+1:03d}"
                
                book_copy = BookCopy(
                    barcode=barcode_text,
                    book_id=new_book.book_id,
                    status=BookStatus.AVAILABLE,
                    location=f"Kệ {chr(65 + (i % 26))}{(i // 26) + 1}",  # A1, B1, C1...
                    condition=BookCondition.NEW,
                    purchase_date=date.today()
                )
                db.add(book_copy)
                
                # Tạo hình ảnh barcode
                generate_barcode(barcode_text)
            
            db.commit()
            flash(f'Đã tạo sách "{title}" với {quantity_int} bản sao thành công!', 'success')
            return redirect(url_for('book_detail', book_id=new_book.book_id))
        
        # GET - Hiển thị form
        categories = db.query(Category).all()
        publishers = db.query(Publisher).all()
        authors = db.query(Author).all()
        
        return render_template('book_create.html', 
                             categories=categories,
                             publishers=publishers,
                             authors=authors)
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('books'))
    finally:
        db.close()


@app.route('/book/<int:book_id>/edit', methods=['GET', 'POST'])
@employee_required
def book_edit(book_id):
    """Sửa thông tin sách - Nhân viên"""
    db = get_db()
    try:
        book = db.query(Book).filter(Book.book_id == book_id).first()
        if not book:
            flash('Không tìm thấy sách!', 'danger')
            return redirect(url_for('books'))
        
        if request.method == 'POST':
            book.isbn = request.form.get('isbn', '').strip() or None
            book.title = request.form.get('title', '').strip()
            book.publication_year = int(request.form.get('publication_year', '').strip()) if request.form.get('publication_year', '').strip() else None
            book.language = request.form.get('language', '').strip() or None
            book.pages = int(request.form.get('pages', '').strip()) if request.form.get('pages', '').strip() else None
            book.price = int(request.form.get('price', '').strip()) if request.form.get('price', '').strip() else None
            book.description = request.form.get('description', '').strip() or None
            book.category_id = int(request.form.get('category_id', '').strip()) if request.form.get('category_id', '').strip() else None
            
            # Xử lý Publisher
            publisher_name = request.form.get('publisher_name', '').strip()
            if publisher_name:
                publisher = db.query(Publisher).filter(Publisher.publisher_name == publisher_name).first()
                if not publisher:
                    publisher = Publisher(publisher_name=publisher_name)
                    db.add(publisher)
                    db.flush()
                book.publisher_id = publisher.publisher_id
            else:
                book.publisher_id = None
            
            # Xử lý ảnh
            if 'remove_image' in request.form and book.image:
                # Xóa file cũ
                old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], book.image)
                if os.path.exists(old_image_path):
                    os.remove(old_image_path)
                book.image = None
            
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename and allowed_file(file.filename):
                    # Xóa ảnh cũ nếu có
                    if book.image:
                        old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], book.image)
                        if os.path.exists(old_image_path):
                            os.remove(old_image_path)
                    
                    # Lưu ảnh mới
                    filename = secure_filename(file.filename)
                    import uuid
                    ext = filename.rsplit('.', 1)[1].lower()
                    image_filename = f"{uuid.uuid4().hex}.{ext}"
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
                    book.image = image_filename
            
            # Cập nhật tác giả
            author_ids = request.form.getlist('author_ids')
            book.authors.clear()
            if author_ids:
                for author_id in author_ids:
                    author = db.query(Author).filter(Author.author_id == int(author_id)).first()
                    if author:
                        book.authors.append(author)
            
            # Thêm bản sao mới nếu có
            quantity = request.form.get('quantity', '0').strip()
            quantity_int = int(quantity) if quantity else 0
            if quantity_int > 0:
                # Lấy số thứ tự hiện tại cao nhất
                existing_copies = db.query(BookCopy).filter(BookCopy.book_id == book_id).all()
                max_sequence = len(existing_copies)
                
                for i in range(quantity_int):
                    sequence = max_sequence + i + 1
                    barcode_text = f"BC{book_id:04d}{sequence:03d}"
                    
                    book_copy = BookCopy(
                        barcode=barcode_text,
                        book_id=book_id,
                        status=BookStatus.AVAILABLE,
                        location=f"Kệ {chr(65 + (sequence % 26))}{(sequence // 26) + 1}",
                        condition=BookCondition.NEW,
                        purchase_date=date.today()
                    )
                    db.add(book_copy)
                    
                    # Tạo hình ảnh barcode
                    generate_barcode(barcode_text)
            
            db.commit()
            if quantity_int > 0:
                flash(f'Đã cập nhật sách "{book.title}" và thêm {quantity_int} bản sao mới!', 'success')
            else:
                flash(f'Đã cập nhật sách "{book.title}" thành công!', 'success')
            return redirect(url_for('book_detail', book_id=book_id))
        
        # GET - Hiển thị form
        categories = db.query(Category).all()
        publishers = db.query(Publisher).all()
        authors = db.query(Author).all()
        
        return render_template('book_edit.html',
                             book=book,
                             categories=categories,
                             publishers=publishers,
                             authors=authors)
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('books'))
    finally:
        db.close()


@app.route('/book/<int:book_id>/delete', methods=['POST'])
@manager_required
def book_delete(book_id):
    """Xóa sách - Quản lý trở lên"""
    db = get_db()
    try:
        book = db.query(Book).filter(Book.book_id == book_id).first()
        if not book:
            flash('Không tìm thấy sách!', 'danger')
            return redirect(url_for('books'))
        
        # Kiểm tra xem còn bản sao không
        if book.book_copies:
            flash('Không thể xóa sách còn bản sao! Vui lòng xóa tất cả bản sao trước.', 'danger')
            return redirect(url_for('book_detail', book_id=book_id))
        
        book_title = book.title
        db.delete(book)
        db.commit()
        
        flash(f'Đã xóa sách "{book_title}" thành công!', 'success')
        return redirect(url_for('books'))
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('books'))
    finally:
        db.close()


@app.route('/users')
@employee_required
def users():
    """Danh sách độc giả - Nhân viên"""
    db = get_db()
    try:
        search = request.args.get('search', '').strip()
        
        query = db.query(User)
        if search:
            query = query.filter(
                (User.full_name.ilike(f'%{search}%')) | 
                (User.card_number.ilike(f'%{search}%')) |
                (User.phone.ilike(f'%{search}%'))
            )
        
        users_list = query.all()
        return render_template('users.html', users=users_list, search=search)
    finally:
        db.close()


@app.route('/user/create', methods=['GET', 'POST'])
@admin_required
def user_create():
    """Tạo độc giả mới - Chỉ Admin"""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip()
        password = request.form.get('password', '').strip()
        card_status = request.form.get('card_status', 'active')
        
        if not all([full_name, phone, password]):
            flash('Vui lòng nhập đầy đủ thông tin bắt buộc!', 'danger')
            return render_template('user_create.html')
        
        db = get_db()
        try:
            # Kiểm tra phone đã tồn tại
            if db.query(User).filter(User.phone == phone).first():
                flash('Số điện thoại đã được đăng ký!', 'danger')
                return render_template('user_create.html')
            
            # Tạo card_number tự động
            card_number = f"DG{random.randint(10000, 99999)}"
            while db.query(User).filter(User.card_number == card_number).first():
                card_number = f"DG{random.randint(10000, 99999)}"
            
            # Tạo user mới
            new_user = User(
                card_number=card_number,
                full_name=full_name,
                phone=phone,
                email=email if email else None,
                address=address if address else None,
                card_status=CardStatus[card_status.upper()]
            )
            new_user.set_password(password)
            
            db.add(new_user)
            db.commit()
            
            flash(f'Đã tạo độc giả "{full_name}" với số thẻ {card_number} thành công!', 'success')
            return redirect(url_for('users'))
        except Exception as e:
            db.rollback()
            flash(f'Lỗi: {str(e)}', 'danger')
        finally:
            db.close()
    
    return render_template('user_create.html')


@app.route('/user/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def user_edit(user_id):
    """Sửa thông tin độc giả - Chỉ Admin"""
    db = get_db()
    try:
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            flash('Không tìm thấy độc giả!', 'danger')
            return redirect(url_for('users'))
        
        if request.method == 'POST':
            user.full_name = request.form.get('full_name', '').strip()
            user.phone = request.form.get('phone', '').strip()
            user.email = request.form.get('email', '').strip() or None
            user.address = request.form.get('address', '').strip() or None
            user.card_status = CardStatus[request.form.get('card_status', 'active').upper()]
            
            # Đổi mật khẩu nếu có
            new_password = request.form.get('new_password', '').strip()
            if new_password:
                user.set_password(new_password)
            
            db.commit()
            flash(f'Đã cập nhật thông tin độc giả "{user.full_name}" thành công!', 'success')
            return redirect(url_for('users'))
        
        return render_template('user_edit.html', user=user)
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('users'))
    finally:
        db.close()


@app.route('/user/<int:user_id>/delete', methods=['POST'])
@admin_required
def user_delete(user_id):
    """Xóa độc giả - Chỉ Admin"""
    db = get_db()
    try:
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            flash('Không tìm thấy độc giả!', 'danger')
            return redirect(url_for('users'))
        
        # Kiểm tra xem còn phiếu mượn đang hoạt động không
        active_borrows = db.query(BorrowSlip).filter(
            BorrowSlip.user_id == user_id,
            BorrowSlip.status == BorrowSlipStatus.BORROWED
        ).count()
        
        if active_borrows > 0:
            flash('Không thể xóa độc giả còn phiếu mượn đang hoạt động!', 'danger')
            return redirect(url_for('users'))
        
        db.delete(user)
        db.commit()
        flash(f'Đã xóa độc giả {user.full_name}!', 'success')
        return redirect(url_for('users'))
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('users'))
    finally:
        db.close()


@app.route('/activate-cards')
@employee_required
def activate_cards():
    """Kích hoạt thẻ chờ - Chỉ Admin và Quản lý"""
    # Kiểm tra quyền: chỉ Admin và Manager
    if current_user.role not in [EmployeeRole.ADMIN, EmployeeRole.MANAGER]:
        flash('Bạn không có quyền truy cập chức năng này! Chỉ Admin và Quản lý mới có thể kích hoạt thẻ.', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        search = request.args.get('search', '').strip()
        
        # Lấy danh sách thẻ INACTIVE
        query = db.query(User).filter(User.card_status == CardStatus.INACTIVE)
        
        if search:
            query = query.filter(
                (User.full_name.ilike(f'%{search}%')) | 
                (User.card_number.ilike(f'%{search}%')) |
                (User.phone.ilike(f'%{search}%'))
            )
        
        inactive_users = query.order_by(User.user_id.desc()).all()
        
        # Thống kê
        inactive_count = db.query(User).filter(User.card_status == CardStatus.INACTIVE).count()
        activated_today = db.query(User).filter(
            User.card_status == CardStatus.ACTIVE,
            func.date(User.card_issue_date) == date.today()
        ).count()
        
        return render_template('activate_cards.html',
                             inactive_users=inactive_users,
                             inactive_count=inactive_count,
                             activated_today=activated_today,
                             search=search)
    finally:
        db.close()


@app.route('/activate-card/<int:user_id>', methods=['POST'])
@employee_required
def activate_card(user_id):
    """Kích hoạt thẻ - Chỉ Admin và Quản lý"""
    # Kiểm tra quyền: chỉ Admin và Manager
    if current_user.role not in [EmployeeRole.ADMIN, EmployeeRole.MANAGER]:
        flash('Bạn không có quyền kích hoạt thẻ!', 'danger')
        return redirect(url_for('activate_cards'))
    
    db = get_db()
    try:
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            flash('Không tìm thấy độc giả!', 'danger')
            return redirect(url_for('activate_cards'))
        
        if user.card_status == CardStatus.ACTIVE:
            flash('Thẻ đã được kích hoạt trước đó!', 'warning')
            return redirect(url_for('activate_cards'))
        
        # Kích hoạt thẻ
        user.card_status = CardStatus.ACTIVE
        user.card_issue_date = date.today()
        user.card_expiry_date = date.today().replace(year=date.today().year + 1)  # Hạn 1 năm
        
        db.commit()
        flash(f'Đã kích hoạt thẻ thành công cho {user.full_name} (Số thẻ: {user.card_number})!', 'success')
        return redirect(url_for('activate_cards'))
        
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('activate_cards'))
    finally:
        db.close()


@app.route('/borrow-slips')
@librarian_required
def borrow_slips():
    """Danh sách phiếu mượn - Chỉ Thủ thư và Admin"""
    """Danh sách phiếu mượn"""
    db = get_db()
    try:
        status_filter = request.args.get('status', '')
        
        query = db.query(BorrowSlip)
        if status_filter:
            query = query.filter(BorrowSlip.status == status_filter)
        
        slips_list = query.order_by(BorrowSlip.borrow_date.desc()).all()
        
        # Calculate stats
        borrowed_count = db.query(BorrowSlip).filter(BorrowSlip.status == 'borrowed').count()
        pending_count = db.query(BorrowSlip).filter(BorrowSlip.status == 'pending').count()
        
        # Count returned today
        from datetime import date
        today = date.today()
        returned_today = db.query(BorrowSlip).filter(
            BorrowSlip.status == 'returned',
            func.date(BorrowSlip.return_date) == today
        ).count()
        
        # Count overdue
        overdue_count = db.query(BorrowSlip).filter(
            BorrowSlip.status == 'borrowed',
            BorrowSlip.due_date < today
        ).count()
        
        return render_template('borrow_slips.html', 
                             slips=slips_list, 
                             status_filter=status_filter,
                             borrowed_count=borrowed_count,
                             pending_count=pending_count,
                             returned_today=returned_today,
                             overdue_count=overdue_count)
    finally:
        db.close()


@app.route('/borrow-slip/<int:slip_id>')
@librarian_required
def borrow_slip_detail(slip_id):
    """Chi tiết phiếu mượn - Chỉ Thủ thư và Admin"""
    """Chi tiết phiếu mượn"""
    db = get_db()
    try:
        slip = db.query(BorrowSlip).filter(BorrowSlip.slip_id == slip_id).first()
        if not slip:
            flash('Không tìm thấy phiếu mượn!', 'danger')
            return redirect(url_for('borrow_slips'))
        
        return render_template('borrow_slip_detail.html', slip=slip)
    finally:
        db.close()


# ==================== QUẢN LÝ MƯỢN TRẢ ====================

@app.route('/borrow/pending')
@employee_required
def borrow_pending():
    """Danh sách phiếu mượn chờ duyệt - Nhân viên"""
    db = get_db()
    try:
        # Lấy phiếu chờ duyệt
        pending_slips = db.query(BorrowSlip).filter(
            BorrowSlip.status == BorrowSlipStatus.PENDING
        ).order_by(BorrowSlip.borrow_date.desc()).all()
        
        # Thống kê
        pending_count = len(pending_slips)
        borrowed_count = db.query(BorrowSlip).filter(
            BorrowSlip.status == BorrowSlipStatus.BORROWED
        ).count()
        overdue_count = db.query(BorrowSlip).filter(
            BorrowSlip.status == BorrowSlipStatus.BORROWED,
            BorrowSlip.due_date < datetime.now()
        ).count()
        
        return render_template('borrow_pending.html',
                             pending_slips=pending_slips,
                             pending_count=pending_count,
                             borrowed_count=borrowed_count,
                             overdue_count=overdue_count)
    finally:
        db.close()


@app.route('/borrow/<int:slip_id>/approve', methods=['POST'])
@employee_required
def approve_borrow(slip_id):
    """Duyệt phiếu mượn - Chỉ Admin và Thủ thư"""
    # Kiểm tra quyền: chỉ Admin và Librarian
    if current_user.role not in [EmployeeRole.ADMIN, EmployeeRole.LIBRARIAN]:
        flash('Bạn không có quyền duyệt phiếu mượn! Chỉ Admin và Thủ thư mới có thể duyệt.', 'danger')
        return redirect(url_for('borrow_pending'))
    
    db = get_db()
    try:
        slip = db.query(BorrowSlip).filter(BorrowSlip.slip_id == slip_id).first()
        if not slip:
            flash('Không tìm thấy phiếu mượn!', 'danger')
            return redirect(url_for('borrow_pending'))
        
        if slip.status != BorrowSlipStatus.PENDING:
            flash('Phiếu mượn này không ở trạng thái chờ duyệt!', 'warning')
            return redirect(url_for('borrow_pending'))
        
        # Duyệt phiếu
        slip.status = BorrowSlipStatus.BORROWED
        slip.employee_id = current_user.employee_id
        
        # Cập nhật trạng thái sách
        for detail in slip.borrow_details:
            detail.book_copy.status = BookStatus.BORROWED
        
        db.commit()
        flash(f'Đã duyệt phiếu mượn #{slip_id} thành công!', 'success')
        return redirect(url_for('borrow_pending'))
        
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('borrow_pending'))
    finally:
        db.close()


@app.route('/borrow/<int:slip_id>/reject', methods=['POST'])
@employee_required
def reject_borrow(slip_id):
    """Từ chối phiếu mượn - Chỉ Admin và Thủ thư"""
    # Kiểm tra quyền: chỉ Admin và Librarian
    if current_user.role not in [EmployeeRole.ADMIN, EmployeeRole.LIBRARIAN]:
        flash('Bạn không có quyền từ chối phiếu mượn!', 'danger')
        return redirect(url_for('borrow_pending'))
    
    db = get_db()
    try:
        slip = db.query(BorrowSlip).filter(BorrowSlip.slip_id == slip_id).first()
        if not slip:
            flash('Không tìm thấy phiếu mượn!', 'danger')
            return redirect(url_for('borrow_pending'))
        
        if slip.status != BorrowSlipStatus.PENDING:
            flash('Phiếu mượn này không ở trạng thái chờ duyệt!', 'warning')
            return redirect(url_for('borrow_pending'))
        
        reason = request.form.get('reason', '').strip()
        if not reason:
            flash('Vui lòng nhập lý do từ chối!', 'danger')
            return redirect(url_for('borrow_pending'))
        
        # Từ chối phiếu
        slip.status = BorrowSlipStatus.CANCELLED
        slip.notes = f"Từ chối: {reason}"
        
        # Trả lại trạng thái sách
        for detail in slip.borrow_details:
            detail.book_copy.status = BookStatus.AVAILABLE
        
        db.commit()
        flash(f'Đã từ chối phiếu mượn {slip.slip_code}. Lý do: {reason}', 'success')
        return redirect(url_for('borrow_pending'))
        
    except Exception as e:
        db.rollback()
        flash(f'Lỗi khi từ chối phiếu mượn: {str(e)}', 'danger')
        return redirect(url_for('borrow_pending'))
    finally:
        db.close()


@app.route('/borrow/<int:slip_id>/return', methods=['GET', 'POST'])
@employee_required
def return_form(slip_id):
    """Form trả sách - Nhân viên"""
    db = get_db()
    try:
        slip = db.query(BorrowSlip).filter(BorrowSlip.slip_id == slip_id).first()
        if not slip:
            flash('Không tìm thấy phiếu mượn!', 'danger')
            return redirect(url_for('borrow_pending'))
        
        if slip.status != BorrowSlipStatus.BORROWED:
            flash('Phiếu mượn này không ở trạng thái đang mượn!', 'warning')
            return redirect(url_for('borrow_pending'))
        
        # Tính số ngày quá hạn (chính xác theo giờ)
        overdue_days = 0
        overdue_hours = 0
        overdue_text = ""
        if slip.due_date < datetime.now():
            overdue_timedelta = datetime.now() - slip.due_date
            overdue_days = overdue_timedelta.days
            overdue_hours = overdue_timedelta.seconds // 3600
            
            if overdue_days > 0:
                if overdue_hours > 0:
                    overdue_text = f"{overdue_days} ngày {overdue_hours} giờ"
                else:
                    overdue_text = f"{overdue_days} ngày"
            else:
                overdue_text = f"{overdue_hours} giờ"
        
        return render_template('return_form.html', slip=slip, overdue_days=overdue_days, overdue_text=overdue_text)
    finally:
        db.close()


@app.route('/borrow/<int:slip_id>/process-return', methods=['POST'])
@employee_required
def process_return(slip_id):
    """Xử lý trả sách - Nhân viên"""
    db = get_db()
    try:
        slip = db.query(BorrowSlip).filter(BorrowSlip.slip_id == slip_id).first()
        if not slip:
            flash('Không tìm thấy phiếu mượn!', 'danger')
            return redirect(url_for('borrow_pending'))
        
        # Tính số ngày quá hạn
        overdue_days = 0
        if slip.due_date < datetime.now():
            overdue_days = (datetime.now() - slip.due_date).days
        
        total_fine = 0
        all_returned = True
        
        # Xử lý từng sách
        for detail in slip.borrow_details:
            if detail.actual_return_date:
                continue  # Đã trả rồi
            
            status = request.form.get(f'status_{detail.detail_id}')
            condition = request.form.get(f'condition_{detail.detail_id}', 'good')
            notes = request.form.get(f'notes_{detail.detail_id}', '').strip()
            
            # Lấy rating và feedback
            rating = request.form.get(f'rating_{detail.detail_id}')
            feedback = request.form.get(f'feedback_{detail.detail_id}', '').strip()
            
            if not status:
                all_returned = False
                continue
            
            # Cập nhật ngày trả
            detail.actual_return_date = date.today()
            
            # Lưu đánh giá nếu có
            if rating and int(rating) > 0:
                from app.models import BookReview
                review = BookReview(
                    book_id=detail.book_copy.book_id,
                    user_id=slip.user_id,
                    borrow_detail_id=detail.detail_id,
                    rating=int(rating),
                    feedback=feedback if feedback else None
                )
                db.add(review)
            
            # Tính phạt
            fine_amount = 0
            fine_reason = []
            
            if status == 'returned':
                # Trả đầy đủ
                detail.book_copy.status = BookStatus.AVAILABLE
                
                # Phạt quá hạn: 10,000đ/ngày (~417đ/giờ)
                if overdue_days > 0 or overdue_hours > 0:
                    # Tính tổng giờ quá hạn
                    total_overdue_hours = (overdue_days * 24) + overdue_hours
                    overdue_fine = min(int(total_overdue_hours * 10000 / 24), 500000)  # 10k/ngày = ~417đ/giờ
                    fine_amount += overdue_fine
                    
                    if overdue_days > 0:
                        if overdue_hours > 0:
                            fine_reason.append(f"Quá hạn {overdue_days} ngày {overdue_hours} giờ")
                        else:
                            fine_reason.append(f"Quá hạn {overdue_days} ngày")
                    else:
                        fine_reason.append(f"Quá hạn {overdue_hours} giờ")
                
                # Phạt hư hỏng
                if condition == 'damaged':
                    book_price = detail.book_copy.book.price or 100000
                    damage_fine = int(book_price * 0.3)
                    fine_amount += damage_fine
                    fine_reason.append(f"Hư hỏng sách (30% giá)")
                    detail.book_copy.condition = BookCondition.DAMAGED
                    detail.book_copy.status = BookStatus.MAINTENANCE
                else:
                    detail.book_copy.condition = BookCondition(condition.upper())
                
            elif status == 'lost':
                # Mất sách
                detail.is_lost = True
                detail.book_copy.status = BookStatus.LOST
                
                book_price = detail.book_copy.book.price or 100000
                processing_fee = 50000
                
                fine_amount = book_price + processing_fee
                fine_reason.append(f"Mất sách (giá {book_price:,.0f}đ + phí 50,000đ)")
                
                # Cộng phạt quá hạn
                if overdue_days > 0 or overdue_hours > 0:
                    total_overdue_hours = (overdue_days * 24) + overdue_hours
                    overdue_fine = min(int(total_overdue_hours * 10000 / 24), 500000)
                    fine_amount += overdue_fine
                    
                    if overdue_days > 0:
                        if overdue_hours > 0:
                            fine_reason.append(f"Quá hạn {overdue_days} ngày {overdue_hours} giờ")
                        else:
                            fine_reason.append(f"Quá hạn {overdue_days} ngày")
                    else:
                        fine_reason.append(f"Quá hạn {overdue_hours} giờ")
            
            # Ghi chú
            if notes:
                detail.return_notes = notes
            
            # Tạo Fine nếu có phạt
            if fine_amount > 0:
                fine = Fine(
                    user_id=slip.user_id,
                    slip_id=slip.slip_id,
                    amount=fine_amount,
                    reason=" + ".join(fine_reason),
                    status=FineStatus.UNPAID,
                    fine_date=date.today()
                )
                db.add(fine)
                total_fine += fine_amount
        
        # Cập nhật trạng thái phiếu
        if all_returned:
            slip.status = BorrowSlipStatus.RETURNED
        
        db.commit()
        
        if total_fine > 0:
            flash(f'✅ Đã xử lý trả sách thành công! Tổng phạt: {total_fine:,.0f}đ', 'warning')
        else:
            flash('✅ Đã xử lý trả sách thành công! Không có phạt.', 'success')
        
        return redirect(url_for('borrow_pending'))
        
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('return_form', slip_id=slip_id))
    finally:
        db.close()


@app.route('/borrow/borrowed')
@employee_required
def borrow_borrowed():
    """Danh sách phiếu đang mượn - Nhân viên"""
    db = get_db()
    try:
        # Lấy phiếu đang mượn
        borrowed_slips = db.query(BorrowSlip).filter(
            BorrowSlip.status == BorrowSlipStatus.BORROWED
        ).order_by(BorrowSlip.due_date.asc()).all()
        
        # Thống kê
        borrowed_count = len(borrowed_slips)
        overdue_count = db.query(BorrowSlip).filter(
            BorrowSlip.status == BorrowSlipStatus.BORROWED,
            BorrowSlip.due_date < datetime.now()
        ).count()
        returned_today = db.query(BorrowSlip).filter(
            BorrowSlip.status == BorrowSlipStatus.RETURNED,
            func.date(BorrowSlip.due_date) == datetime.now().date()
        ).count()
        
        return render_template('borrow_borrowed.html',
                             borrowed_slips=borrowed_slips,
                             borrowed_count=borrowed_count,
                             overdue_count=overdue_count,
                             returned_today=returned_today,
                             today=datetime.now())
    finally:
        db.close()


@app.route('/categories')
@manager_required
def categories():
    """Danh sách thể loại - Quản lý trở lên"""
    db = get_db()
    try:
        categories_list = db.query(Category).all()
        
        # Đếm số sách cho mỗi thể loại
        for cat in categories_list:
            cat.book_count = db.query(Book).filter(Book.category_id == cat.category_id).count()
        
        return render_template('categories.html', categories=categories_list)
    finally:
        db.close()


@app.route('/category/create', methods=['GET', 'POST'])
@manager_required
def category_create():
    """Tạo thể loại mới - Quản lý trở lên"""
    if request.method == 'POST':
        category_code = request.form.get('category_code', '').strip()
        category_name = request.form.get('category_name', '').strip()
        description = request.form.get('description', '').strip()
        
        if not all([category_code, category_name]):
            flash('Vui lòng nhập đầy đủ mã và tên thể loại!', 'danger')
            return render_template('category_create.html')
        
        db = get_db()
        try:
            # Kiểm tra mã đã tồn tại
            if db.query(Category).filter(Category.category_code == category_code).first():
                flash('Mã thể loại đã tồn tại!', 'danger')
                return render_template('category_create.html')
            
            new_category = Category(
                category_code=category_code,
                category_name=category_name,
                description=description if description else None
            )
            
            db.add(new_category)
            db.commit()
            
            flash(f'Đã tạo thể loại "{category_name}" thành công!', 'success')
            return redirect(url_for('categories'))
        except Exception as e:
            db.rollback()
            flash(f'Lỗi: {str(e)}', 'danger')
        finally:
            db.close()
    
    return render_template('category_create.html')


@app.route('/category/<int:category_id>/edit', methods=['GET', 'POST'])
@manager_required
def category_edit(category_id):
    """Sửa thể loại - Quản lý trở lên"""
    db = get_db()
    try:
        category = db.query(Category).filter(Category.category_id == category_id).first()
        if not category:
            flash('Không tìm thấy thể loại!', 'danger')
            return redirect(url_for('categories'))
        
        if request.method == 'POST':
            category.category_code = request.form.get('category_code', '').strip()
            category.category_name = request.form.get('category_name', '').strip()
            category.description = request.form.get('description', '').strip() or None
            
            db.commit()
            flash(f'Đã cập nhật thể loại "{category.category_name}" thành công!', 'success')
            return redirect(url_for('categories'))
        
        return render_template('category_edit.html', category=category)
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('categories'))
    finally:
        db.close()


@app.route('/category/<int:category_id>/delete', methods=['POST'])
@manager_required
def category_delete(category_id):
    """Xóa thể loại - Quản lý trở lên"""
    db = get_db()
    try:
        category = db.query(Category).filter(Category.category_id == category_id).first()
        if not category:
            flash('Không tìm thấy thể loại!', 'danger')
            return redirect(url_for('categories'))
        
        # Kiểm tra còn sách không
        book_count = db.query(Book).filter(Book.category_id == category_id).count()
        if book_count > 0:
            flash(f'Không thể xóa thể loại còn {book_count} sách!', 'danger')
            return redirect(url_for('categories'))
        
        category_name = category.category_name
        db.delete(category)
        db.commit()
        
        flash(f'Đã xóa thể loại "{category_name}" thành công!', 'success')
        return redirect(url_for('categories'))
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('categories'))
    finally:
        db.close()


@app.route('/authors')
@manager_required
def authors():
    """Danh sách tác giả - Quản lý trở lên"""
    db = get_db()
    try:
        search = request.args.get('search', '').strip()
        
        query = db.query(Author)
        if search:
            query = query.filter(Author.full_name.ilike(f'%{search}%'))
        
        authors_list = query.all()
        
        # Đếm số sách cho mỗi tác giả
        for author in authors_list:
            author.book_count = len(author.books)
        
        return render_template('authors.html', authors=authors_list, search=search)
    finally:
        db.close()


@app.route('/author/create', methods=['GET', 'POST'])
@manager_required
def author_create():
    """Tạo tác giả mới - Quản lý trở lên"""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        date_of_birth = request.form.get('date_of_birth', '').strip()
        nationality = request.form.get('nationality', '').strip()
        biography = request.form.get('biography', '').strip()
        
        if not full_name:
            flash('Vui lòng nhập tên tác giả!', 'danger')
            return render_template('author_create.html')
        
        db = get_db()
        try:
            new_author = Author(
                full_name=full_name,
                date_of_birth=date.fromisoformat(date_of_birth) if date_of_birth else None,
                nationality=nationality if nationality else None,
                biography=biography if biography else None
            )
            
            db.add(new_author)
            db.commit()
            
            flash(f'Đã tạo tác giả "{full_name}" thành công!', 'success')
            return redirect(url_for('authors'))
        except Exception as e:
            db.rollback()
            flash(f'Lỗi: {str(e)}', 'danger')
        finally:
            db.close()
    
    return render_template('author_create.html')


@app.route('/author/<int:author_id>/edit', methods=['GET', 'POST'])
@manager_required
def author_edit(author_id):
    """Sửa tác giả - Quản lý trở lên"""
    db = get_db()
    try:
        author = db.query(Author).filter(Author.author_id == author_id).first()
        if not author:
            flash('Không tìm thấy tác giả!', 'danger')
            return redirect(url_for('authors'))
        
        if request.method == 'POST':
            author.full_name = request.form.get('full_name', '').strip()
            date_of_birth = request.form.get('date_of_birth', '').strip()
            author.date_of_birth = date.fromisoformat(date_of_birth) if date_of_birth else None
            author.nationality = request.form.get('nationality', '').strip() or None
            author.biography = request.form.get('biography', '').strip() or None
            
            db.commit()
            flash(f'Đã cập nhật tác giả "{author.full_name}" thành công!', 'success')
            return redirect(url_for('authors'))
        
        return render_template('author_edit.html', author=author)
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('authors'))
    finally:
        db.close()


@app.route('/author/<int:author_id>/delete', methods=['POST'])
@manager_required
def author_delete(author_id):
    """Xóa tác giả - Quản lý trở lên"""
    db = get_db()
    try:
        author = db.query(Author).filter(Author.author_id == author_id).first()
        if not author:
            flash('Không tìm thấy tác giả!', 'danger')
            return redirect(url_for('authors'))
        
        # Kiểm tra còn sách không
        book_count = len(author.books)
        if book_count > 0:
            flash(f'Không thể xóa tác giả còn {book_count} sách!', 'danger')
            return redirect(url_for('authors'))
        
        author_name = author.full_name
        db.delete(author)
        db.commit()
        
        flash(f'Đã xóa tác giả "{author_name}" thành công!', 'success')
        return redirect(url_for('authors'))
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('authors'))
    finally:
        db.close()


# ==================== SETTINGS ROUTES ====================

@app.route('/settings')
@admin_required
def settings():
    """Trang cài đặt hệ thống - Chỉ Admin"""
    return render_template('settings.html')


@app.route('/settings/update', methods=['POST'])
@admin_required
def settings_update():
    """Cập nhật cài đặt - Chỉ Admin"""
    # TODO: Implement settings update logic
    flash('Cập nhật cài đặt thành công!', 'success')
    return redirect(url_for('settings'))


@app.route('/init-db')
@admin_required
def initialize_db():
    """Khởi tạo database"""
    try:
        init_db()
        flash('Khởi tạo database thành công!', 'success')
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'danger')
    return redirect(url_for('index'))


# ==================== USER (ĐỘC GIẢ) ROUTES ====================

@app.route('/user/home')
@login_required
def user_home():
    """Trang chủ cho độc giả - Hiển thị sách và phần mượn trả"""
    # Chỉ độc giả mới được truy cập
    if not isinstance(current_user, User):
        flash('Trang này chỉ dành cho độc giả!', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        # Thống kê của độc giả
        stats = {
            'borrowing': db.query(BorrowDetail).join(BorrowSlip).filter(
                BorrowSlip.user_id == current_user.user_id,
                BorrowSlip.status == BorrowSlipStatus.BORROWED,
                BorrowDetail.actual_return_date == None
            ).count(),
            'overdue': db.query(BorrowSlip).filter(
                BorrowSlip.user_id == current_user.user_id,
                BorrowSlip.status == BorrowSlipStatus.BORROWED,
                BorrowSlip.due_date < datetime.now()
            ).count(),
        }
        
        # Lấy sách đang mượn
        current_borrows = db.query(BorrowDetail).join(BorrowSlip).filter(
            BorrowSlip.user_id == current_user.user_id,
            BorrowSlip.status == BorrowSlipStatus.BORROWED,
            BorrowDetail.actual_return_date == None
        ).order_by(BorrowSlip.due_date).all()
        
        # Đếm phiếu phạt chưa thanh toán
        fines_count = db.query(Fine).filter(
            Fine.user_id == current_user.user_id,
            Fine.status == FineStatus.UNPAID
        ).count()
        
        # Lấy danh sách sách với pagination
        search = request.args.get('search', '').strip()
        category_id = request.args.get('category', '')
        status = request.args.get('status', '')
        page = request.args.get('page', 1, type=int)
        per_page = 8  # 2 hàng x 4 cột
        
        query = db.query(Book)
        
        # Filter by search
        if search:
            query = query.outerjoin(Book.authors).filter(
                (Book.title.ilike(f'%{search}%')) | 
                (Book.isbn.ilike(f'%{search}%')) |
                (Author.full_name.ilike(f'%{search}%'))
            )
        
        # Filter by category
        if category_id:
            query = query.filter(Book.category_id == category_id)
        
        # Đếm tổng số sách
        total_books = query.distinct().count()
        
        # Lấy sách theo trang
        books_list = query.distinct().offset((page - 1) * per_page).limit(per_page).all()
        
        # Filter by availability status
        if status == 'available':
            books_list = [book for book in books_list if any(copy.status == BookStatus.AVAILABLE for copy in book.book_copies)]
        
        # Tính tổng số trang
        total_pages = (total_books + per_page - 1) // per_page
        
        # Tính rating trung bình cho mỗi sách
        from app.models import BookReview
        book_ratings = {}
        for book in books_list:
            rating_data = db.query(
                func.avg(BookReview.rating).label('avg_rating'),
                func.count(BookReview.review_id).label('review_count')
            ).filter(BookReview.book_id == book.book_id).first()
            
            book_ratings[book.book_id] = {
                'avg_rating': round(rating_data.avg_rating, 1) if rating_data.avg_rating else 0,
                'review_count': rating_data.review_count
            }
        
        categories = db.query(Category).all()
        
        return render_template('user_home.html',
                             stats=stats,
                             current_borrows=current_borrows,
                             fines_count=fines_count,
                             books=books_list,
                             book_ratings=book_ratings,
                             categories=categories,
                             page=page,
                             total_pages=total_pages,
                             today=datetime.now(),
                             timedelta=timedelta)
    finally:
        db.close()


@app.route('/user/dashboard')
@login_required
def user_dashboard():
    """Dashboard thống kê cho độc giả (trang phụ)"""
    # Chỉ độc giả mới được truy cập
    if not isinstance(current_user, User):
        flash('Trang này chỉ dành cho độc giả!', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        # Thống kê của độc giả
        stats = {
            'borrowing': db.query(BorrowDetail).join(BorrowSlip).filter(
                BorrowSlip.user_id == current_user.user_id,
                BorrowSlip.status == BorrowSlipStatus.BORROWED,
                BorrowDetail.actual_return_date == None
            ).count(),
            'overdue': db.query(BorrowSlip).filter(
                BorrowSlip.user_id == current_user.user_id,
                BorrowSlip.status == BorrowSlipStatus.BORROWED,
                BorrowSlip.due_date < datetime.now()
            ).count(),
            'total_borrowed': db.query(BorrowSlip).filter(
                BorrowSlip.user_id == current_user.user_id
            ).count(),
        }
        
        # Lấy sách đang mượn
        current_borrows = db.query(BorrowDetail).join(BorrowSlip).filter(
            BorrowSlip.user_id == current_user.user_id,
            BorrowSlip.status == BorrowSlipStatus.BORROWED,
            BorrowDetail.actual_return_date == None
        ).order_by(BorrowSlip.due_date).all()
        
        # Lấy phiếu phạt chưa thanh toán
        fines = db.query(Fine).filter(
            Fine.user_id == current_user.user_id,
            Fine.status == FineStatus.UNPAID
        ).all()
        
        return render_template('user_dashboard.html',
                             stats=stats,
                             current_borrows=current_borrows,
                             fines=fines,
                             today=datetime.now())
    finally:
        db.close()


@app.route('/user/books')
@login_required
def user_books():
    """Redirect từ user_books sang user_home"""
    return redirect(url_for('user_home'))
    
    db = get_db()
    try:
        search = request.args.get('search', '').strip()
        category_id = request.args.get('category', '')
        status = request.args.get('status', '')
        page = request.args.get('page', 1, type=int)
        per_page = 8  # 2 hàng x 4 cột
        
        query = db.query(Book)
        
        # Filter by search
        if search:
            query = query.join(Book.authors).filter(
                (Book.title.ilike(f'%{search}%')) | 
                (Book.isbn.ilike(f'%{search}%')) |
                (Author.full_name.ilike(f'%{search}%'))
            )
        
        # Filter by category
        if category_id:
            query = query.filter(Book.category_id == category_id)
        
        # Đếm tổng số
        total_books = query.distinct().count()
        
        # Lấy sách theo trang
        books_list = query.distinct().offset((page - 1) * per_page).limit(per_page).all()
        
        # Filter by availability status
        if status == 'available':
            books_list = [book for book in books_list if any(copy.status == BookStatus.AVAILABLE for copy in book.book_copies)]
        elif status == 'borrowed':
            books_list = [book for book in books_list if all(copy.status != BookStatus.AVAILABLE for copy in book.book_copies)]
        
        # Tính tổng số trang
        total_pages = (total_books + per_page - 1) // per_page
        
        # Tính rating trung bình cho mỗi sách
        from app.models import BookReview
        book_ratings = {}
        for book in books_list:
            rating_data = db.query(
                func.avg(BookReview.rating).label('avg_rating'),
                func.count(BookReview.review_id).label('review_count')
            ).filter(BookReview.book_id == book.book_id).first()
            
            book_ratings[book.book_id] = {
                'avg_rating': round(rating_data.avg_rating, 1) if rating_data.avg_rating else 0,
                'review_count': rating_data.review_count
            }
        
        categories = db.query(Category).all()
        
        return render_template('user_books.html', 
                             books=books_list,
                             book_ratings=book_ratings,
                             categories=categories,
                             page=page,
                             total_pages=total_pages,
                             today=datetime.now(),
                             timedelta=timedelta)
    finally:
        db.close()


@app.route('/user/book/<int:book_id>')
@login_required
def user_book_detail(book_id):
    """Chi tiết sách cho độc giả"""
    # Chỉ độc giả mới được truy cập
    if not isinstance(current_user, User):
        flash('Trang này chỉ dành cho độc giả!', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        book = db.query(Book).filter(Book.book_id == book_id).first()
        if not book:
            flash('Không tìm thấy sách!', 'danger')
            return redirect(url_for('user_books'))
        
        # Phân trang bản sao
        page = request.args.get('page', 1, type=int)
        per_page = 3  # 3 bản sao mỗi trang
        
        copies_query = db.query(BookCopy).filter(BookCopy.book_id == book_id)
        total_copies = copies_query.count()
        copies = copies_query.offset((page - 1) * per_page).limit(per_page).all()
        
        # Tính tổng số trang
        total_pages = (total_copies + per_page - 1) // per_page
        
        return render_template('book_detail.html', 
                             book=book, 
                             copies=copies,
                             page=page,
                             total_pages=total_pages,
                             total_copies=total_copies)
    finally:
        db.close()


@app.route('/user/borrow-book', methods=['POST'])
@login_required
def user_borrow_book():
    """Độc giả mượn sách"""
    # Chỉ độc giả mới được mượn sách
    if not isinstance(current_user, User):
        flash('Chỉ độc giả mới có thể mượn sách!', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        book_copy_id = request.form.get('book_copy_id')
        borrow_days = request.form.get('borrow_days', '14')
        
        # Xử lý số ngày mượn
        if borrow_days == 'custom':
            borrow_days = request.form.get('custom_days', '14')
        borrow_days = float(borrow_days)  # Chấp nhận phân số cho mượn theo giờ
        
        # Giới hạn 0.02-90 ngày (0.02 ngày = 30 phút)
        if borrow_days < 0.02 or borrow_days > 90:
            flash('Thời hạn mượn phải từ 30 phút đến 90 ngày!', 'warning')
            return redirect(url_for('user_home'))
        
        if not book_copy_id:
            flash('Vui lòng chọn bản sao sách!', 'danger')
            return redirect(url_for('user_home'))
        
        # Kiểm tra bản sao sách
        book_copy = db.query(BookCopy).filter(BookCopy.copy_id == book_copy_id).first()
        if not book_copy:
            flash('Không tìm thấy bản sao sách!', 'danger')
            return redirect(url_for('user_books'))
        
        if book_copy.status != BookStatus.AVAILABLE:
            flash('Sách này hiện không có sẵn để mượn!', 'warning')
            return redirect(url_for('user_books'))
        
        # Kiểm tra trạng thái thẻ độc giả
        if current_user.card_status != CardStatus.ACTIVE:
            flash('⚠️ Thẻ của bạn chưa được kích hoạt! Vui lòng đến thư viện để kích hoạt thẻ trước khi mượn sách.', 'danger')
            return redirect(url_for('user_home'))
        
        # Kiểm tra số lượng sách đang mượn
        current_borrowing = db.query(BorrowDetail).join(BorrowSlip).filter(
            BorrowSlip.user_id == current_user.user_id,
            BorrowSlip.status == BorrowSlipStatus.BORROWED,
            BorrowDetail.actual_return_date == None
        ).count()
        
        if current_borrowing >= 5:  # Giới hạn 5 sách
            flash('Bạn đã mượn tối đa 5 sách! Vui lòng trả sách trước khi mượn tiếp.', 'warning')
            return redirect(url_for('user_dashboard'))
        
        # Kiểm tra phiếu phạt chưa thanh toán
        unpaid_fines = db.query(Fine).filter(
            Fine.user_id == current_user.user_id,
            Fine.status == FineStatus.UNPAID
        ).count()
        
        if unpaid_fines > 0:
            flash('Bạn có phiếu phạt chưa thanh toán! Vui lòng thanh toán trước khi mượn sách.', 'warning')
            return redirect(url_for('user_my_fines'))
        
        # Tạo phiếu mượn mới hoặc thêm vào phiếu hiện tại
        active_slip = db.query(BorrowSlip).filter(
            BorrowSlip.user_id == current_user.user_id,
            BorrowSlip.status == BorrowSlipStatus.BORROWED,
            BorrowSlip.borrow_date == date.today()
        ).first()
        
        if not active_slip:
            # Tạo slip_code tự động
            last_slip = db.query(BorrowSlip).order_by(BorrowSlip.slip_id.desc()).first()
            slip_number = (last_slip.slip_id + 1) if last_slip else 1
            slip_code = f"BS{slip_number:06d}"
            
            # Tính ngày trả dựa trên số ngày mượn (hỗ trợ phân số cho mượn theo giờ)
            from datetime import datetime
            borrow_datetime = datetime.now()
            due_datetime = borrow_datetime + timedelta(days=borrow_days)
            
            active_slip = BorrowSlip(
                slip_code=slip_code,
                user_id=current_user.user_id,
                employee_id=None,  # Chưa có nhân viên xử lý, chờ duyệt
                borrow_date=borrow_datetime,
                due_date=due_datetime,
                status=BorrowSlipStatus.PENDING  # Chờ duyệt
            )
            db.add(active_slip)
            db.flush()
        
        # Tạo chi tiết mượn
        borrow_detail = BorrowDetail(
            slip_id=active_slip.slip_id,
            copy_id=book_copy.copy_id
        )
        db.add(borrow_detail)
        
        # Cập nhật trạng thái sách - Chờ duyệt
        book_copy.status = BookStatus.BORROWED
        
        db.commit()
        
        flash(f'✅ Đã tạo yêu cầu mượn sách "{book_copy.book.title}" thành công! Hạn trả: {active_slip.due_date.strftime("%d/%m/%Y")}. Vui lòng chờ thư viện xác nhận.', 'success')
        return redirect(url_for('user_my_borrows'))
        
    except Exception as e:
        db.rollback()
        flash(f'Lỗi: {str(e)}', 'danger')
        return redirect(url_for('user_books'))
    finally:
        db.close()


@app.route('/user/my-borrows')
@login_required
def user_my_borrows():
    """Phiếu mượn của độc giả"""
    # Chỉ độc giả mới được truy cập
    if not isinstance(current_user, User):
        flash('Trang này chỉ dành cho độc giả!', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        filter_type = request.args.get('filter', 'all')
        page = request.args.get('page', 1, type=int)
        per_page = 3  # 3 phiếu/trang
        
        query = db.query(BorrowSlip).filter(BorrowSlip.user_id == current_user.user_id)
        
        if filter_type == 'borrowing':
            query = query.filter(BorrowSlip.status == BorrowSlipStatus.BORROWED)
        elif filter_type == 'returned':
            query = query.filter(BorrowSlip.status == BorrowSlipStatus.RETURNED)
        elif filter_type == 'overdue':
            query = query.filter(
                BorrowSlip.status == BorrowSlipStatus.BORROWED,
                BorrowSlip.due_date < datetime.now()
            )
        
        # Đếm tổng số
        total_slips = query.count()
        
        # Lấy theo trang
        borrow_slips = query.order_by(BorrowSlip.borrow_date.desc()).offset((page - 1) * per_page).limit(per_page).all()
        
        # Tính tổng số trang
        total_pages = (total_slips + per_page - 1) // per_page
        
        return render_template('user_my_borrows.html',
                             borrow_slips=borrow_slips,
                             page=page,
                             total_pages=total_pages,
                             today=datetime.now())
    finally:
        db.close()


@app.route('/user/borrow-detail/<int:slip_id>')
@login_required
def user_borrow_detail(slip_id):
    """Chi tiết phiếu mượn của độc giả"""
    # Chỉ độc giả mới được truy cập
    if not isinstance(current_user, User):
        flash('Trang này chỉ dành cho độc giả!', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        slip = db.query(BorrowSlip).filter(
            BorrowSlip.slip_id == slip_id,
            BorrowSlip.user_id == current_user.user_id
        ).first()
        
        if not slip:
            flash('Không tìm thấy phiếu mượn!', 'danger')
            return redirect(url_for('user_my_borrows'))
        
        return render_template('borrow_slip_detail.html', slip=slip, today=datetime.now())
    finally:
        db.close()


@app.route('/user/my-fines')
@login_required
def user_my_fines():
    """Phiếu phạt của độc giả"""
    # Chỉ độc giả mới được truy cập
    if not isinstance(current_user, User):
        flash('Trang này chỉ dành cho độc giả!', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 3  # 3 phiếu phạt/trang
        
        # Đếm tổng số
        total_fines = db.query(Fine).filter(Fine.user_id == current_user.user_id).count()
        
        # Lấy theo trang
        fines = db.query(Fine).filter(Fine.user_id == current_user.user_id).order_by(Fine.issue_date.desc()).offset((page - 1) * per_page).limit(per_page).all()
        
        # Tính tổng số trang
        total_pages = (total_fines + per_page - 1) // per_page
        
        total_unpaid = db.query(func.sum(Fine.amount)).filter(
            Fine.user_id == current_user.user_id,
            Fine.status == FineStatus.UNPAID
        ).scalar() or 0
        
        return render_template('user_my_fines.html',
                             fines=fines,
                             total_unpaid=total_unpaid,
                             page=page,
                             total_pages=total_pages)
    finally:
        db.close()


# ==================== ĐĂNG KÝ API BLUEPRINT ====================
from web.api import api
app.register_blueprint(api)


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🌐 HỆ THỐNG QUẢN LÝ THƯ VIỆN - WEB APPLICATION")
    print("=" * 60)
    print("📌 Web Interface: http://localhost:5000")
    print("📌 API Endpoints: http://localhost:5000/api")
    print("🔐 API sử dụng JWT Authentication")
    print("🛑 Nhấn Ctrl+C để thoát")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
