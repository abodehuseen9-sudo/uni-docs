"""
Tests for Role-Based Access Control (RBAC), departmental permissions,
and Administrator User Management functions (approvals, role changes, deactivation).
"""
from app.models import Document, Category, User
from app.utils import can_access_document
from app.extensions import db


def test_unauthenticated_redirect(client):
    """Accessing protected routes without login redirects to /auth/login."""
    routes = ['/', '/documents/', '/generation/', '/archive/', '/workflow/', '/auth/users']
    for route in routes:
        response = client.get(route)
        assert response.status_code == 302
        assert '/auth/login' in response.headers['Location']


def test_authenticated_access_dashboard(client, staff_user):
    """Logged in staff can access dashboard."""
    client.post(
        '/auth/login',
        data={'username': 'staff_test', 'password': 'StaffPass123!'},
        follow_redirects=True,
    )
    response = client.get('/')
    assert response.status_code == 200
    assert b'Administrative Dashboard' in response.data


def test_admin_role_check(app, admin_user, staff_user):
    """Test is_admin helper."""
    with app.app_context():
        admin = User.query.filter_by(username='admin_test').first()
        staff = User.query.filter_by(username='staff_test').first()
        assert admin.is_admin() is True
        assert staff.is_admin() is False


def test_department_document_access(app, admin_user, staff_user):
    """Test department-based document access control rules."""
    with app.app_context():
        admin = User.query.filter_by(username='admin_test').first()
        staff = User.query.filter_by(username='staff_test').first()  # department: Computer Engineering - Al-Nahrain University

        # Document belonging to the (single) department
        doc_dept = Document(
            title='Department Doc',
            department='Computer Engineering - Al-Nahrain University',
            uploader_id=admin.id,
            status='Approved',
        )
        # Document with a mismatching department (synthetic legacy value, blocked from staff)
        doc_other = Document(
            title='Other Dept Doc',
            department='Legacy Department',
            uploader_id=admin.id,
            status='Approved',
        )
        # Unrestricted Document (department=None)
        doc_open = Document(
            title='University General Announcement',
            department=None,
            uploader_id=admin.id,
            status='Approved',
        )

        db.session.add_all([doc_dept, doc_other, doc_open])
        db.session.commit()

        # Admin can access all
        assert can_access_document(admin, doc_dept) is True
        assert can_access_document(admin, doc_other) is True
        assert can_access_document(admin, doc_open) is True

        # Staff can access a document in their (single) department
        assert can_access_document(staff, doc_dept) is True
        # Staff CANNOT access a document with a different department
        assert can_access_document(staff, doc_other) is False
        # Staff can access an open (unrestricted) document
        assert can_access_document(staff, doc_open) is True


def test_uploader_always_has_access(app, staff_user):
    """Document uploader has access even if departments don't match."""
    with app.app_context():
        staff = User.query.filter_by(username='staff_test').first()
        doc = Document(
            title='My Personal Request',
            department='Legacy Department',
            uploader_id=staff.id,
            status='Pending',
        )
        db.session.add(doc)
        db.session.commit()

        assert can_access_document(staff, doc) is True


def test_user_management_access_restricted_to_admin(client, admin_user, staff_user):
    """Staff is denied access (403) to /auth/users; Admin is allowed (200)."""
    # 1. Staff attempt -> 403 Forbidden
    client.post('/auth/login', data={'username': 'staff_test', 'password': 'StaffPass123!'}, follow_redirects=True)
    resp_staff = client.get('/auth/users')
    assert resp_staff.status_code == 403

    # Logout
    client.get('/auth/logout')

    # 2. Admin attempt -> 200 OK
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp_admin = client.get('/auth/users')
    assert resp_admin.status_code == 200
    assert b'User Management' in resp_admin.data


def test_admin_approve_user_flow(client, admin_user, pending_user, app):
    """Admin approves pending user; user can subsequently log in."""
    target_id = pending_user.id
    # 1. Before approval, pending user cannot log in
    resp_before = client.post('/auth/login', data={'username': 'pending_test', 'password': 'PendingPass123!'}, follow_redirects=True)
    assert b'waiting for admin approval' in resp_before.data.lower()

    # 2. Admin logs in and approves user
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp_approve = client.post(f'/auth/users/{target_id}/approve', follow_redirects=True)
    assert resp_approve.status_code == 200
    assert b'approved successfully' in resp_approve.data.lower()

    # 3. Log out admin
    client.get('/auth/logout')

    # 4. Approved user can now log in successfully
    resp_after = client.post('/auth/login', data={'username': 'pending_test', 'password': 'PendingPass123!'}, follow_redirects=True)
    assert resp_after.status_code == 200
    assert b'Administrative Dashboard' in resp_after.data


def test_admin_reject_user_flow(client, admin_user, pending_user, app):
    """Admin rejects pending user; user receives rejection notice and cannot access."""
    target_id = pending_user.id
    # Admin logs in and rejects
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp_reject = client.post(f'/auth/users/{target_id}/reject', follow_redirects=True)
    assert resp_reject.status_code == 200
    assert b'has been rejected' in resp_reject.data.lower()

    # Log out admin
    client.get('/auth/logout')

    # User attempts login and is denied
    resp_user = client.post('/auth/login', data={'username': 'pending_test', 'password': 'PendingPass123!'}, follow_redirects=True)
    assert resp_user.status_code == 200
    assert b'rejected' in resp_user.data.lower()


def test_admin_cannot_change_roles(client, admin_user, staff_user, app):
    """A regular admin cannot promote/demote accounts; only a super_admin can."""
    target_id = staff_user.id
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)

    resp = client.post(
        f'/auth/users/{target_id}/update',
        data={
            'role': 'admin',
            'department': 'Computer Engineering - Al-Nahrain University',
            'status': 'approved',
            'is_active': '1',
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200

    with app.app_context():
        user = db.session.get(User, target_id)
        assert user.role == 'staff'  # role unchanged for a regular admin
        assert user.department == 'Computer Engineering - Al-Nahrain University'
        assert user.is_active is True


def test_super_admin_promote_and_demote(client, super_admin_user, staff_user, app):
    """A super_admin can promote staff to admin and demote them back to staff."""
    target_id = staff_user.id
    client.post('/auth/login', data={'username': 'superadmin_test', 'password': 'SuperAdminPass123!'}, follow_redirects=True)

    # Promote to admin
    resp = client.post(
        f'/auth/users/{target_id}/update',
        data={
            'role': 'admin',
            'department': 'Computer Engineering - Al-Nahrain University',
            'status': 'approved',
            'is_active': '1',
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        user = db.session.get(User, target_id)
        assert user.role == 'admin'

    # Demote back to staff
    resp = client.post(
        f'/auth/users/{target_id}/update',
        data={
            'role': 'staff',
            'department': 'Computer Engineering - Al-Nahrain University',
            'status': 'approved',
            'is_active': '1',
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        user = db.session.get(User, target_id)
        assert user.role == 'staff'


def test_super_admin_can_view_audit_log(client, super_admin_user):
    """Super admin can open the administrative audit log (200)."""
    client.post('/auth/login', data={'username': 'superadmin_test', 'password': 'SuperAdminPass123!'}, follow_redirects=True)
    resp = client.get('/auth/audit')
    assert resp.status_code == 200
    assert b'Administrator Audit Log' in resp.data


def test_admin_denied_audit_log(client, admin_user):
    """Regular admin is denied (403) from the audit log."""
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp = client.get('/auth/audit')
    assert resp.status_code == 403


def test_admin_self_protection_guard(client, admin_user, app):
    """Admin cannot demote or deactivate their own currently logged in account."""
    target_id = admin_user.id
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)

    # Attempt to demote self to staff
    resp = client.post(
        f'/auth/users/{target_id}/update',
        data={
            'role': 'staff',
            'department': 'Computer Engineering - Al-Nahrain University',
            'status': 'approved',
            'is_active': '1',
        },
        follow_redirects=True,
    )
    assert b'cannot remove the admin role from your own' in resp.data.lower()

    with app.app_context():
        admin = db.session.get(User, target_id)
        assert admin.role == 'admin'  # Unchanged


def test_admin_deactivate_user_flow(client, admin_user, staff_user, app):
    """Admin deactivates an active user; the user can no longer log in."""
    target_id = staff_user.id
    # Admin logs in and deactivates the staff account
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp = client.post(f'/auth/users/{target_id}/deactivate', follow_redirects=True)
    assert resp.status_code == 200
    assert b'has been deactivated' in resp.data.lower()

    # Log out admin
    client.get('/auth/logout')

    # Deactivated user is denied access
    resp_user = client.post('/auth/login', data={'username': 'staff_test', 'password': 'StaffPass123!'}, follow_redirects=True)
    assert resp_user.status_code == 200
    assert b'deactivated' in resp_user.data.lower()

    with app.app_context():
        user = db.session.get(User, target_id)
        assert user.is_active is False


def test_admin_reset_password_flow(client, admin_user, staff_user, app):
    """Admin resets a user's password to the default; the default password then works."""
    target_id = staff_user.id
    # Admin logs in and resets the staff password
    client.post('/auth/login', data={'username': 'admin_test', 'password': 'AdminPass123!'}, follow_redirects=True)
    resp = client.post(f'/auth/users/{target_id}/reset-password', follow_redirects=True)
    assert resp.status_code == 200
    assert 'تم إعادة تعيين كلمة المرور'.encode('utf-8') in resp.data

    # Log out admin
    client.get('/auth/logout')

    # Staff can log in with the default password
    resp_user = client.post('/auth/login', data={'username': 'staff_test', 'password': '12345678'}, follow_redirects=True)
    assert resp_user.status_code == 200
    assert b'Administrative Dashboard' in resp_user.data
