"""
Pytest configuration and shared fixtures for the test suite.
"""
import pytest
from app import create_app, db
from app.models import User, Category


@pytest.fixture(scope='session')
def app():
    """Create application configured for testing."""
    _app = create_app('testing')
    return _app


@pytest.fixture(autouse=True)
def init_db(app):
    """Automatically initialize database schema and seed categories for every test."""
    with app.app_context():
        db.create_all()
        categories = [
            Category(id=1, name='Official Correspondence', name_ar='المراسلات الرسمية'),
            Category(id=2, name='Administrative Requests', name_ar='الطلبات الإدارية'),
            Category(id=3, name='Meeting Minutes', name_ar='محاضر الاجتماعات'),
            Category(id=4, name='Academic Documents', name_ar='الوثائق الأكاديمية'),
            Category(id=5, name='Human Resources Documents', name_ar='وثائق الموارد البشرية'),
            Category(id=6, name='Financial Documents', name_ar='الوثائق المالية'),
        ]
        db.session.add_all(categories)
        db.session.commit()

        yield

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Test client."""
    return app.test_client()


@pytest.fixture
def admin_user(app):
    """Create and return an active admin user."""
    with app.app_context():
        user = User(
            full_name='System Admin Test',
            username='admin_test',
            email='admin_test@uni.edu',
            role='admin',
            department='Computer Engineering - Al-Nahrain University',
            status='approved',
            is_active=True,
        )
        user.set_password('AdminPass123!')
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        db.session.expunge(user)
        return user


@pytest.fixture
def super_admin_user(app):
    """Create and return an active super admin user."""
    with app.app_context():
        user = User(
            full_name='Super Admin Test',
            username='superadmin_test',
            email='superadmin_test@uni.edu',
            role='super_admin',
            department='Computer Engineering - Al-Nahrain University',
            status='approved',
            is_active=True,
        )
        user.set_password('SuperAdminPass123!')
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        db.session.expunge(user)
        return user


@pytest.fixture
def staff_user(app):
    """Create and return an active staff user."""
    with app.app_context():
        user = User(
            full_name='CS Staff Test',
            username='staff_test',
            email='staff_test@uni.edu',
            role='staff',
            department='Computer Engineering - Al-Nahrain University',
            status='approved',
            is_active=True,
        )
        user.set_password('StaffPass123!')
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        db.session.expunge(user)
        return user


@pytest.fixture
def deactivated_user(app):
    """Create and return a deactivated user."""
    with app.app_context():
        user = User(
            full_name='Deactivated Test',
            username='deactivated_test',
            email='deactivated@uni.edu',
            role='staff',
            department='Computer Engineering - Al-Nahrain University',
            status='approved',
            is_active=False,
        )
        user.set_password('StaffPass123!')
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        db.session.expunge(user)
        return user


@pytest.fixture
def pending_user(app):
    """Create and return a user awaiting administrator approval."""
    with app.app_context():
        user = User(
            full_name='Pending Applicant',
            username='pending_test',
            email='pending@uni.edu',
            role='staff',
            department='Computer Engineering - Al-Nahrain University',
            status='pending',
            is_active=True,
        )
        user.set_password('PendingPass123!')
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        db.session.expunge(user)
        return user


@pytest.fixture
def rejected_user(app):
    """Create and return a user whose registration was rejected."""
    with app.app_context():
        user = User(
            full_name='Rejected Applicant',
            username='rejected_test',
            email='rejected@uni.edu',
            role='staff',
            department='Computer Engineering - Al-Nahrain University',
            status='rejected',
            is_active=True,
        )
        user.set_password('RejectedPass123!')
        db.session.add(user)
        db.session.commit()
        db.session.refresh(user)
        db.session.expunge(user)
        return user
