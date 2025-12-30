"""
JWT Authentication helpers
"""
from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from app.models.employee import EmployeeRole


def jwt_required_with_role(*allowed_roles):
    """
    Decorator để kiểm tra JWT token và role
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            
            user_role = claims.get('role')
            user_type = claims.get('user_type')
            
            # Kiểm tra role
            if allowed_roles and user_role not in allowed_roles:
                return jsonify({
                    'success': False,
                    'message': f'Bạn không có quyền truy cập. Yêu cầu: {", ".join(allowed_roles)}'
                }), 403
            
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def admin_required(fn):
    """Chỉ Admin mới được truy cập"""
    return jwt_required_with_role('admin')(fn)


def manager_required(fn):
    """Admin hoặc Manager được truy cập"""
    return jwt_required_with_role('admin', 'manager')(fn)


def librarian_required(fn):
    """Admin hoặc Librarian được truy cập"""
    return jwt_required_with_role('admin', 'librarian')(fn)


def employee_required(fn):
    """Tất cả nhân viên (Admin, Manager, Librarian) được truy cập"""
    return jwt_required_with_role('admin', 'manager', 'librarian')(fn)
