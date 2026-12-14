"""
Role-based access control helpers and other reusable decorators.
"""
from functools import wraps
from flask import abort
from flask_login import current_user


def roles_required(*roles):
    """
    View decorator that restricts access to users whose role is in *roles*.
    Raises 401 if unauthenticated, 403 if wrong role.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def admin_required(f):
    """Shortcut decorator: admin and super_admin roles."""
    return roles_required('admin', 'super_admin')(f)


def super_admin_required(f):
    """Shortcut decorator: super_admin role only."""
    return roles_required('super_admin')(f)


def can_access_document(user, document) -> bool:
    """
    Check if a user has permission to access or view a given document.
    - Admins have full access to all documents.
    - Document uploader always has access.
    - Staff in the same department as the document have access.
    - Unrestricted (department=None) documents are accessible to staff.
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_admin():
        return True
    if document.uploader_id == user.id:
        return True
    if not document.department or document.department == user.department:
        return True
    return False


def check_document_access(document):
    """Raise 403 if current_user is not authorized to access document."""
    if not can_access_document(current_user, document):
        abort(403)

