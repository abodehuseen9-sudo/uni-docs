"""
Tests for authentication functionality:
- Login, logout, password hashing, and session management
- Deactivated, pending, and rejected account handling
- Staff registration (sign up) with password policy
- Role escalation prevention (preventing admin role injection on sign up)
"""
import re

import pytest

from app.models import User
from app.extensions import db
from app.auth.forms import SignupForm


def _extract_hidden_value(html, name):
    """Extract the value of a hidden <input> by its name attribute."""
    tag = re.search(r'<input\b[^>]*\bname="' + re.escape(name) + r'"[^>]*>', html)
    if not tag:
        return None
    value = re.search(r'\bvalue="([^"]*)"', tag.group(0))
    return value.group(1) if value else None


def _signup_captcha(client):
    """Render the signup form and return its (question, answer) hidden captcha pair."""
    html = client.get('/auth/signup').data.decode('utf-8')
    return _extract_hidden_value(html, 'captcha_question'), _extract_hidden_value(html, 'captcha_result')


def test_user_password_hashing(app):
    """Test setting and verifying password hashes."""
    with app.app_context():
        user = User(username='test_hash', email='hash@uni.edu', role='staff')
        user.set_password('Secret123')
        assert user.password_hash != 'Secret123'
        assert user.check_password('Secret123') is True
        assert user.check_password('WrongPass') is False


def test_login_page_renders(client):
    """Verify login page displays properly with form fields."""
    response = client.get('/auth/login')
    assert response.status_code == 200
    assert b'Sign In' in response.data
    assert b'Username' in response.data
    assert b'Password' in response.data


def test_login_success(client, staff_user):
    """Test successful login redirects to dashboard."""
    response = client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/') or 'dashboard' in response.headers['Location']


def test_login_invalid_credentials(client, staff_user):
    """Test login failure with incorrect password displays error message."""
    response = client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'WrongPassword!'},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b'Invalid username or password' in response.data


def test_login_nonexistent_user(client):
    """Test login failure with nonexistent username."""
    response = client.post(
        '/auth/login',
        data={'username': 'nonexistent', 'password': 'AnyPassword123!'},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b'Invalid username or password' in response.data


def test_login_deactivated_account(client, deactivated_user):
    """Test deactivated account is denied access."""
    response = client.post(
        '/auth/login',
        data={'username': 'deactivated_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b'deactivated' in response.data.lower()


def test_login_pending_approval(client, pending_user):
    """Test accounts pending approval cannot log in and see waiting message."""
    response = client.post(
        '/auth/login',
        data={'username': 'pending_test', 'password': 'PendingPass123!'},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b'waiting for admin approval' in response.data.lower()


def test_login_after_approval(client, app, pending_user):
    """
    Test complete lifecycle:
    1. Pending user cannot log in (waiting for admin approval message).
    2. Admin approves the user account (status='approved').
    3. User logs in successfully with original credentials and reaches the dashboard.
    """
    # 1. Attempt login before approval -> denied
    resp_before = client.post(
        '/auth/login',
        data={'username': 'pending_test', 'password': 'PendingPass123!'},
        follow_redirects=True,
    )
    assert resp_before.status_code == 200
    assert b'waiting for admin approval' in resp_before.data.lower()

    # 2. Approve user in database
    with app.app_context():
        user = User.query.filter_by(username='pending_test').first()
        assert user is not None
        user.status = 'approved'
        db.session.commit()

    # 3. Attempt login after approval -> success
    resp_after = client.post(
        '/auth/login',
        data={'username': 'pending_test', 'password': 'PendingPass123!'},
        follow_redirects=False,
    )
    assert resp_after.status_code == 302
    assert resp_after.headers['Location'].endswith('/') or 'dashboard' in resp_after.headers['Location']

    # Follow redirect to dashboard to verify session is authenticated
    resp_dashboard = client.get('/', follow_redirects=True)
    assert resp_dashboard.status_code == 200
    assert b'pending_test' in resp_dashboard.data or b'Dashboard' in resp_dashboard.data


def test_login_rejected_account(client, rejected_user):
    """Test rejected registration accounts are denied access."""
    response = client.post(
        '/auth/login',
        data={'username': 'rejected_test', 'password': 'RejectedPass123!'},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b'rejected' in response.data.lower()


def test_logout(client, staff_user):
    """Test logging out terminates the session and redirects to login."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )
    response = client.get('/auth/logout', follow_redirects=True)
    assert response.status_code == 200
    assert b'logged out' in response.data.lower()


def test_signup_page_renders(client):
    """Test registration page renders with all required form controls."""
    response = client.get('/auth/signup')
    assert response.status_code == 200
    assert b'Request Staff Account' in response.data
    assert b'Full Name' in response.data
    assert b'Username' in response.data
    assert b'University Email' in response.data
    assert b'Department' in response.data
    assert b'Password' in response.data


def test_signup_first_user_admin_and_second_user_staff(client, app):
    """First user becomes admin, subsequent users become staff; all await admin approval."""
    question, answer = _signup_captcha(client)

    # 1. First user registers -> admin (pending approval)
    resp1 = client.post(
        '/auth/signup',
        data={
            'full_name': 'First User Admin',
            'username': 'first_admin',
            'email': 'first_admin@university.edu',
            'department': 'Computer Engineering - Al-Nahrain University',
            'password': 'SecurePassword2026!',
            'confirm_password': 'SecurePassword2026!',
            'captcha_question': question,
            'captcha_result': answer,
            'captcha_answer': answer,
        },
        follow_redirects=True,
    )
    assert resp1.status_code == 200
    assert 'تم إرسال طلبك بنجاح' in resp1.data.decode('utf-8')

    question, answer = _signup_captcha(client)

    # 2. Second user registers -> staff (pending approval)
    resp2 = client.post(
        '/auth/signup',
        data={
            'full_name': 'Second User Staff',
            'username': 'second_staff',
            'email': 'second_staff@university.edu',
            'department': 'Computer Engineering - Al-Nahrain University',
            'password': 'SecurePassword2026!',
            'confirm_password': 'SecurePassword2026!',
            'captcha_question': question,
            'captcha_result': answer,
            'captcha_answer': answer,
        },
        follow_redirects=True,
    )
    assert resp2.status_code == 200

    with app.app_context():
        u1 = User.query.filter_by(username='first_admin').first()
        u2 = User.query.filter_by(username='second_staff').first()
        assert u1 is not None and u1.role == 'admin'
        assert u1.status == 'pending' and u1.is_active is False
        assert u2 is not None and u2.role == 'staff'
        assert u2.status == 'pending' and u2.is_active is False


def test_signup_role_escalation_prevention(client, app, admin_user):
    """
    Security test: ensure that attempting to pass role='admin' in POST payload
    is completely disregarded and subsequent user is still created as staff.
    """
    question, answer = _signup_captcha(client)

    response = client.post(
        '/auth/signup',
        data={
            'full_name': 'Hacker Attempt',
            'username': 'hack_admin',
            'email': 'hacker@university.edu',
            'department': 'Computer Engineering - Al-Nahrain University',
            'password': 'SecurePassword2026!',
            'confirm_password': 'SecurePassword2026!',
            'role': 'admin',  # Injected malicious role parameter
            'captcha_question': question,
            'captcha_result': answer,
            'captcha_answer': answer,
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        user = User.query.filter_by(username='hack_admin').first()
        assert user is not None
        assert user.role == 'staff'  # Must still be staff, never admin
        assert user.status == 'pending'
        assert user.is_active is False


def test_signup_password_strength_validation(client):
    """Test password strength validation rejects weak passwords."""
    # 1. Too short (<8 chars)
    resp1 = client.post('/auth/signup', data={
        'full_name': 'Weak User',
        'username': 'weak_user1',
        'email': 'weak1@uni.edu',
        'department': 'Computer Engineering - Al-Nahrain University',
        'password': 'Pass1!',
        'confirm_password': 'Pass1!',
    })
    assert b'at least 8 characters' in resp1.data

    # 2. No uppercase
    resp2 = client.post('/auth/signup', data={
        'full_name': 'Weak User',
        'username': 'weak_user2',
        'email': 'weak2@uni.edu',
        'department': 'Computer Engineering - Al-Nahrain University',
        'password': 'lowercase123!',
        'confirm_password': 'lowercase123!',
    })
    assert b'uppercase' in resp2.data

    # 3. No lowercase
    resp3 = client.post('/auth/signup', data={
        'full_name': 'Weak User',
        'username': 'weak_user3',
        'email': 'weak3@uni.edu',
        'department': 'Computer Engineering - Al-Nahrain University',
        'password': 'UPPERCASE123!',
        'confirm_password': 'UPPERCASE123!',
    })
    assert b'lowercase' in resp3.data

    # 4. No number or symbol
    resp4 = client.post('/auth/signup', data={
        'full_name': 'Weak User',
        'username': 'weak_user4',
        'email': 'weak4@uni.edu',
        'department': 'Computer Engineering - Al-Nahrain University',
        'password': 'NoNumberOrSymbolHere',
        'confirm_password': 'NoNumberOrSymbolHere',
    })
    assert b'number' in resp4.data or b'symbol' in resp4.data


def test_signup_password_mismatch(client):
    """Test password confirmation mismatch fails."""
    resp = client.post('/auth/signup', data={
        'full_name': 'Mismatch User',
        'username': 'mismatch_user',
        'email': 'mismatch@uni.edu',
        'department': 'Computer Engineering - Al-Nahrain University',
        'password': 'Password123!',
        'confirm_password': 'DifferentPassword123!',
    })
    assert b'Passwords must match' in resp.data


def test_signup_rejects_wrong_captcha(client):
    """Signup with a wrong math captcha answer is rejected."""
    question, answer = _signup_captcha(client)
    wrong_answer = str(int(answer) + 1)

    response = client.post(
        '/auth/signup',
        data={
            'full_name': 'Bot Attempt',
            'username': 'bot_user',
            'email': 'bot@university.edu',
            'department': 'Computer Engineering - Al-Nahrain University',
            'password': 'SecurePassword2026!',
            'confirm_password': 'SecurePassword2026!',
            'captcha_question': question,
            'captcha_result': answer,
            'captcha_answer': wrong_answer,
        },
    )
    assert response.status_code == 200
    assert 'إجابة خاطئة، أنت تبدو كبوت' in response.data.decode('utf-8')


@pytest.mark.parametrize('email', [
    'user@university.edu',
    'user@uni.edu',
    'user@gmail.com',
    'user@yahoo.com',
    'user@outlook.com',
])
def test_validate_university_email_accepts_allowed_domains(app, email):
    """validate_university_email passes for approved domains."""
    with app.app_context():
        form = SignupForm(meta={'csrf': False})
        form.email.data = email
        form.email.validate(form)
        assert form.email.errors == []


def test_validate_university_email_rejects_disallowed_domain(app):
    """validate_university_email rejects emails outside the approved domain list."""
    with app.app_context():
        form = SignupForm(meta={'csrf': False})
        form.email.data = 'user@example.com'
        form.email.validate(form)
        assert form.email.errors
        assert 'approved domain' in form.email.errors[0]


def test_reset_password_flow(client, app, staff_user):
    """Full password reset: request -> set a new password -> log in with it."""
    # 1. Request a reset for the staff user's email
    resp = client.post('/auth/reset-request', data={'email': staff_user.email}, follow_redirects=True)
    assert resp.status_code == 200
    assert 'تم إرسال رابط إعادة تعيين كلمة المرور' in resp.data.decode('utf-8')

    # 2. Read the one-time token stored in the database
    with app.app_context():
        user = User.query.filter_by(username=staff_user.username).first()
        token = user.reset_token
        assert token is not None

    # 3. Set a new password using the token
    resp2 = client.post(
        f'/auth/reset-password/{token}',
        data={'password': 'NewSecurePass123!', 'confirm_password': 'NewSecurePass123!'},
        follow_redirects=True,
    )
    assert resp2.status_code == 200
    assert b'reset successfully' in resp2.data.lower()

    # 4. Log in with the new password
    resp3 = client.post(
        '/auth/login',
        data={'username': staff_user.username, 'password': 'NewSecurePass123!'},
        follow_redirects=True,
    )
    assert resp3.status_code == 200
    assert b'Administrative Dashboard' in resp3.data

    # 5. Token is cleared after use (single-use)
    with app.app_context():
        user = User.query.filter_by(username=staff_user.username).first()
        assert user.reset_token is None


def test_reset_request_unknown_email(client):
    """Requesting a reset for an unknown email shows an error."""
    resp = client.post('/auth/reset-request', data={'email': 'ghost@unknown.com'}, follow_redirects=True)
    assert resp.status_code == 200
    assert 'البريد الإلكتروني غير مسجل' in resp.data.decode('utf-8')


def test_reset_password_invalid_token(client):
    """An invalid reset token redirects back to the request page."""
    resp = client.get('/auth/reset-password/invalid-token', follow_redirects=True)
    assert resp.status_code == 200
    assert 'غير صالح' in resp.data.decode('utf-8')


def test_settings_update_profile(client, app, staff_user):
    """A logged-in user can update their full name and password via settings."""
    # Log in
    client.post('/auth/login', data={'username': 'staff_test', 'password': 'StaffPass123!'}, follow_redirects=True)

    # Settings page renders
    resp = client.get('/auth/settings')
    assert resp.status_code == 200
    assert b'Account Settings' in resp.data

    # Update full name and set a new password
    resp2 = client.post(
        '/auth/settings',
        data={'full_name': 'Updated Staff Name', 'new_password': 'NewSecurePass123!'},
        follow_redirects=True,
    )
    assert resp2.status_code == 200
    assert b'updated successfully' in resp2.data.lower()

    with app.app_context():
        user = User.query.filter_by(username='staff_test').first()
        assert user.full_name == 'Updated Staff Name'
        assert user.check_password('NewSecurePass123!') is True
