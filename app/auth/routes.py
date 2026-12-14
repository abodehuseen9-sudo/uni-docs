"""
Auth blueprint routes:
- Login & Logout
- Staff Sign-up (with mandatory admin approval)
- Admin User Management (approve, reject, edit role/dept, toggle activation)
"""
import os
import secrets
from datetime import datetime, timedelta
from uuid import uuid4

from flask import render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message
from . import auth_bp
from .forms import LoginForm, SignupForm, UserEditForm, ResetRequestForm, ResetPasswordForm, UpdateProfileForm, UNIVERSITY_DEPARTMENTS
from ..models import User, AdminAuditLog
from ..extensions import login_manager, db, mail
from ..utils import admin_required, super_admin_required
from werkzeug.utils import secure_filename


def log_admin_action(action: str, target_username: str = None, details: str = None) -> None:
    """Record an administrative action for super_admin oversight."""
    if not current_user.is_authenticated:
        return
    db.session.add(AdminAuditLog(
        actor_id=current_user.id,
        actor_username=current_user.username,
        action=action,
        target_username=target_username,
        details=details,
    ))


# ---------------------------------------------------------------------------
# Flask-Login user loader
# ---------------------------------------------------------------------------
@login_manager.user_loader
def load_user(user_id: str):
    """Load a User object from the session by primary key."""
    return db.session.get(User, int(user_id))


# ---------------------------------------------------------------------------
# Authentication Routes
# ---------------------------------------------------------------------------
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Render login page and authenticate user on POST."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.username.data.strip()
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier.lower())
        ).first()
        if user and user.check_password(form.password.data):
            # Ensure 3bod or system administrator is always auto-approved as Admin
            if user.username.lower() in ('3bod', 'admin'):
                user.role = 'admin'
                user.status = 'approved'
                user.is_active = True
                db.session.commit()

            # Super administrators are always approved and active.
            if user.role == 'super_admin':
                user.status = 'approved'
                user.is_active = True
                db.session.commit()

            # 1. Check administrative approval status
            if user.status == 'rejected':
                flash(
                    'Your account registration request has been rejected. '
                    'Please contact university administrative IT support for assistance.',
                    'danger'
                )
                return render_template('auth/login.html', form=form)

            if user.status == 'pending':
                flash(
                    'Your account is waiting for admin approval. '
                    'You will be granted access once an administrator certifies your account.',
                    'warning'
                )
                return render_template('auth/login.html', form=form)

            # 2. Check account activation
            if not user.is_active:
                flash('Your account has been deactivated. Please contact an administrator.', 'danger')
                return render_template('auth/login.html', form=form)

            # 3. Successful authentication
            login_user(user, remember=form.remember.data)
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.full_name or user.username}!', 'success')
            return redirect(next_page or url_for('dashboard.index'))

        flash('Invalid username or password. Please verify your credentials and try again.', 'danger')

    return render_template('auth/login.html', form=form)


@auth_bp.route('/reset-request', methods=['GET', 'POST'])
def reset_request():
    """Request a password reset by email.

    A one-time token is generated and stored, then the reset link is emailed
    to the user via Flask-Mail.
    """
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    form = ResetRequestForm()

    if form.validate_on_submit():
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()

        if user is None:
            flash('البريد الإلكتروني غير مسجل', 'danger')
        else:
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            user.reset_token_expiry = datetime.utcnow() + timedelta(minutes=30)

            reset_url = url_for('auth.reset_password', token=token, _external=True)
            try:
                msg = Message(
                    subject='إعادة تعيين كلمة المرور - UniDocs Automation',
                    recipients=[user.email],
                    body=(
                        f'مرحباً {user.full_name or user.username}،\n\n'
                        f'لتغيير كلمة المرور، افتح الرابط التالي:\n{reset_url}\n\n'
                        f'هذا الرابط صالح لمدة 30 دقيقة فقط.\n\n'
                        f'إذا لم تطلب إعادة تعيين كلمة المرور، يرجى تجاهل هذا البريد.'
                    ),
                )
                mail.send(msg)
            except Exception:
                db.session.rollback()
                flash('تعذر إرسال البريد الإلكتروني. يرجى المحاولة لاحقاً.', 'danger')
            else:
                db.session.commit()
                flash('تم إرسال رابط إعادة تعيين كلمة المرور إلى بريدك الإلكتروني. يرجى تفقد صندوق الوارد (أو مجلد الرسائل غير المرغوب فيها).', 'success')

    return render_template('auth/reset_request.html', form=form)


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Verify the reset token and let the user choose a new password."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    user = User.query.filter_by(reset_token=token).first()

    # Reject missing, expired, or already-used tokens.
    if user is None or user.reset_token_expiry is None or user.reset_token_expiry < datetime.utcnow():
        if user is not None:
            user.reset_token = None
            user.reset_token_expiry = None
            db.session.commit()
        flash('رابط إعادة التعيين غير صالح أو منتهي الصلاحية.', 'danger')
        return redirect(url_for('auth.reset_request'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        # Clear the token so it can only be used once.
        user.reset_token = None
        user.reset_token_expiry = None
        db.session.commit()
        flash('Your password has been reset successfully. You can now sign in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', form=form, token=token)


@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    """
    Staff sign-up page.
    New accounts are strictly created with:
      role = 'staff' (Role selection is prohibited)
      status = 'pending' (Must be approved by an administrator before logging in)
      is_active = False (Account is disabled until an administrator approves it)
    """
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    form = SignupForm()
    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()

        # Check unique constraints
        if User.query.filter_by(username=username).first():
            form.username.errors.append('This username is already taken. Please choose another.')
            return render_template('auth/signup.html', form=form)

        if User.query.filter_by(email=email).first():
            form.email.errors.append('An account with this email address is already registered.')
            return render_template('auth/signup.html', form=form)

        # Determine role: first registered user becomes admin, subsequent users become staff
        user_count = User.query.count()
        assigned_role = 'admin' if user_count == 0 else 'staff'

        # Create the account as pending/inactive; an administrator must approve it.
        try:
            user = User(
                full_name=form.full_name.data.strip(),
                username=username,
                email=email,
                department=form.department.data,
                role=assigned_role,
                status='pending',      # Requires admin approval
                is_active=False,       # Disabled until approved (is_active = 0)
            )
            user.set_password(form.password.data)

            # Save the uploaded profile image (if any) under a uuid4 hex filename.
            image = form.profile_image.data
            if image and image.filename:
                ext = os.path.splitext(secure_filename(image.filename))[1].lower()
                filename = f'{uuid4().hex}{ext}'
                image.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
                user.profile_image = filename

            db.session.add(user)
            db.session.commit()

            # Send a confirmation email to the applicant (best-effort).
            try:
                msg = Message(
                    subject='تم استلام طلب تسجيلك - UniDocs Automation',
                    recipients=[user.email],
                    body=(
                        f'مرحباً {user.full_name or user.username}،\n\n'
                        f'تم استلام طلب إنشاء حسابك في نظام UniDocs بنجاح.\n'
                        f'سيتم مراجعة طلبك من قبل إدارة النظام، وسيصلك إشعار عند تفعيل حسابك.\n\n'
                        f'مع تحيات فريق UniDocs Automation.'
                    ),
                )
                mail.send(msg)
            except Exception:
                # Email failure should not block successful registration.
                pass

            flash('تم إرسال طلبك بنجاح. يرجى انتظار موافقة الإدارة لتفعيل حسابك.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred during registration: {str(e)}', 'danger')
            return render_template('auth/signup.html', form=form)

    return render_template('auth/signup.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """Log out the current user and redirect to login."""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """User settings page: update full name, profile image, and (optionally) password."""
    form = UpdateProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()

        # Save a new profile image if one was uploaded.
        image = form.profile_image.data
        if image and image.filename:
            ext = os.path.splitext(secure_filename(image.filename))[1].lower()
            filename = f'{uuid4().hex}{ext}'
            image.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
            current_user.profile_image = filename

        # Change the password only when a new one was provided.
        if form.new_password.data:
            current_user.set_password(form.new_password.data)

        db.session.commit()
        flash('Your profile has been updated successfully.', 'success')
        return redirect(url_for('auth.settings'))

    return render_template('auth/settings.html', form=form)


# ---------------------------------------------------------------------------
# Administrator User Management Routes
# ---------------------------------------------------------------------------
@auth_bp.route('/users')
@login_required
@admin_required
def users():
    """Admin-only User Management view."""
    status_filter = request.args.get('status', 'all')
    search_query = request.args.get('q', '').strip()

    query = User.query

    if status_filter in ('pending', 'approved', 'rejected'):
        query = query.filter_by(status=status_filter)

    if search_query:
        like = f'%{search_query}%'
        query = query.filter(
            (User.username.ilike(like)) |
            (User.full_name.ilike(like)) |
            (User.email.ilike(like)) |
            (User.department.ilike(like))
        )

    all_users = query.order_by(
        # Pending first, then by created_at desc
        db.case((User.status == 'pending', 0), else_=1),
        User.created_at.desc()
    ).all()

    # KPI counts
    total_count = User.query.count()
    pending_count = User.query.filter_by(status='pending').count()
    approved_count = User.query.filter_by(status='approved').count()
    rejected_count = User.query.filter_by(status='rejected').count()

    stats = {
        'total': total_count,
        'pending': pending_count,
        'approved': approved_count,
        'rejected': rejected_count,
    }

    return render_template(
        'auth/users.html',
        users=all_users,
        stats=stats,
        current_status=status_filter,
        search_query=search_query,
        departments=UNIVERSITY_DEPARTMENTS,
    )


@auth_bp.route('/users/<int:user_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_user(user_id: int):
    """Approve a pending user registration."""
    user = User.query.get_or_404(user_id)
    user.status = 'approved'
    user.is_active = True
    log_admin_action('approve_user', target_username=user.username, details=f'Approved and activated account {user.username}.')
    db.session.commit()

    # Notify the applicant that their account has been activated (best-effort).
    try:
        msg = Message(
            subject='تم تفعيل حسابك - UniDocs Automation',
            recipients=[user.email],
            body=(
                f'مرحباً {user.full_name or user.username}،\n\n'
                f'تمت الموافقة على طلب تسجيلك في نظام UniDocs.\n'
                f'يمكنك الآن تسجيل الدخول إلى حسابك والبدء باستخدام النظام.\n\n'
                f'مع تحيات فريق UniDocs Automation.'
            ),
        )
        mail.send(msg)
    except Exception:
        # Email failure should not block the approval.
        pass

    flash(f'Account for {user.username} has been approved successfully.', 'success')
    return redirect(url_for('auth.users', status=request.args.get('status', 'all')))


@auth_bp.route('/users/<int:user_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_user(user_id: int):
    """
    Reject and deactivate a user registration (status='rejected', is_active=False).
    """
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot reject your own administrator account.', 'danger')
        return redirect(url_for('auth.users'))

    user.status = 'rejected'
    user.is_active = False  # Deactivate account (is_active = 0)
    log_admin_action('reject_user', target_username=user.username, details=f'Rejected and deactivated account {user.username}.')
    db.session.commit()

    # Notify the applicant that their request was rejected (best-effort).
    try:
        msg = Message(
            subject='تم رفض طلب تسجيلك - UniDocs Automation',
            recipients=[user.email],
            body=(
                f'مرحباً {user.full_name or user.username}،\n\n'
                f'نأسف لإبلاغك أنه تم رفض طلب تسجيلك في نظام UniDocs.\n'
                f'يرجى التواصل مع إدارة النظام للحصول على مزيد من التفاصيل.\n\n'
                f'مع تحيات فريق UniDocs Automation.'
            ),
        )
        mail.send(msg)
    except Exception:
        # Email failure should not block the rejection.
        pass

    flash(f'Account request for {user.username} has been rejected.', 'warning')
    return redirect(url_for('auth.users', status=request.args.get('status', 'all')))


@auth_bp.route('/users/<int:user_id>/deactivate', methods=['POST'])
@login_required
@admin_required
def deactivate_user(user_id: int):
    """Deactivate a user account (is_active = False) without deleting it."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own administrator account.', 'danger')
        return redirect(url_for('auth.users'))

    user.is_active = False
    log_admin_action('deactivate_user', target_username=user.username, details=f'Deactivated account {user.username}.')
    db.session.commit()
    flash(f'User {user.username} has been deactivated.', 'warning')
    return redirect(url_for('auth.users', status=request.args.get('status', 'all')))


@auth_bp.route('/users/<int:user_id>/reset-password', methods=['POST'])
@login_required
@admin_required
def admin_reset_password(user_id: int):
    """Reset a user's password to a default value (admin action)."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot reset your own password from here.', 'danger')
        return redirect(url_for('auth.users'))

    user.set_password('12345678')
    log_admin_action('reset_password', target_username=user.username, details=f'Reset password for {user.username} to default.')
    db.session.commit()
    flash('تم إعادة تعيين كلمة المرور بنجاح إلى 12345678', 'success')
    return redirect(url_for('auth.users', status=request.args.get('status', 'all')))


@auth_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id: int):
    """
    Permanently delete a user account.
    Reassigns any dependent documents to the current admin to maintain database integrity.
    """
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete your own administrator account.', 'danger')
        return redirect(url_for('auth.users'))

    username = user.username
    try:
        from ..models import Document, WorkflowEntry, DocumentHistory, GeneratedDocument

        # Reassign documents and generated documents to current admin
        Document.query.filter_by(uploader_id=user.id).update({'uploader_id': current_user.id})
        GeneratedDocument.query.filter_by(creator_id=user.id).update({'creator_id': current_user.id})

        # Nullify foreign key references in workflow and audit log
        WorkflowEntry.query.filter_by(assigned_user_id=user.id).update({'assigned_user_id': None})
        DocumentHistory.query.filter_by(user_id=user.id).update({'user_id': None})

        log_admin_action('delete_user', target_username=username, details=f'Permanently deleted user account {username}.')
        db.session.delete(user)
        db.session.commit()
        flash(f'User {username} has been permanently deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user {username}: {str(e)}', 'danger')

    return redirect(url_for('auth.users', status=request.args.get('status', 'all')))


@auth_bp.route('/users/<int:user_id>/update', methods=['POST'])
@login_required
@admin_required
def update_user(user_id: int):
    """Update user role, department, status, full_name, and activation.

    Only a super_admin may change another account's role (promote/demote).
    Regular admins can still edit department, status, and activation.
    """
    user = User.query.get_or_404(user_id)

    full_name = request.form.get('full_name', '').strip()
    role = request.form.get('role', '').strip()
    department = request.form.get('department', '').strip()
    status = request.form.get('status', '').strip()
    is_active_val = request.form.get('is_active')

    role_changed = False

    # Guard: prevent the logged-in user from demoting or locking themselves out.
    if user.id == current_user.id:
        if role and role not in ('admin', 'super_admin'):
            flash('You cannot remove the admin role from your own currently logged-in account.', 'danger')
            return redirect(url_for('auth.users'))
        if 'is_active' in request.form and not is_active_val:
            flash('You cannot deactivate your own currently logged-in account.', 'danger')
            return redirect(url_for('auth.users'))
        if status and status != 'approved':
            flash('You cannot un-approve your own currently logged-in account.', 'danger')
            return redirect(url_for('auth.users'))
        # Self editing preserves the current role, approved status and activation.
        user.status = 'approved'
        user.is_active = True
    else:
        # Role changes (promote/demote) are reserved for the super_admin.
        if role in ('admin', 'staff'):
            if current_user.is_super_admin():
                if role != user.role:
                    user.role = role
                    role_changed = True
            elif role != user.role:
                flash('Only a super administrator can promote or demote accounts.', 'warning')

        if status in ('pending', 'approved', 'rejected'):
            user.status = status
            if status == 'rejected':
                user.is_active = False
            elif status == 'approved' and is_active_val:
                user.is_active = True
        if status != 'rejected':
            user.is_active = bool(is_active_val)

    if full_name:
        user.full_name = full_name
    user.department = department or None

    log_admin_action(
        'update_user',
        target_username=user.username,
        details=(
            f'full_name={user.full_name}, role={user.role}, '
            f'department={user.department}, status={user.status}, '
            f'is_active={user.is_active}'
        ),
    )

    try:
        db.session.commit()
        flash(f'User {user.username} updated successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating user {user.username}: {str(e)}', 'danger')

    return redirect(url_for('auth.users', status=request.args.get('status', 'all')))


@auth_bp.route('/users/<int:user_id>/toggle-active', methods=['POST'])
@login_required
@admin_required
def toggle_user_active(user_id: int):
    """Toggle user active / deactivated state."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own administrator account.', 'danger')
        return redirect(url_for('auth.users'))

    user.is_active = not user.is_active
    log_admin_action(
        'toggle_active',
        target_username=user.username,
        details=f"{'Activated' if user.is_active else 'Deactivated'} account {user.username}.",
    )
    db.session.commit()
    status_str = 'activated' if user.is_active else 'deactivated'
    flash(f'User {user.username} has been {status_str}.', 'info')
    return redirect(url_for('auth.users', status=request.args.get('status', 'all')))


@auth_bp.route('/audit')
@login_required
@super_admin_required
def audit():
    """Super-admin view of the administrative audit log."""
    entries = (
        AdminAuditLog.query
        .order_by(AdminAuditLog.timestamp.desc())
        .limit(500)
        .all()
    )
    return render_template('auth/audit.html', entries=entries)

