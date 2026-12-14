"""
WTForms form definitions for the auth blueprint:
- LoginForm: username + password + remember-me
- SignupForm: full_name + username + email + department + password (with strength rules) + confirmation
- UserEditForm: role + department + status + is_active
"""
import random
import re

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed
from wtforms import StringField, PasswordField, BooleanField, SelectField, SubmitField, FileField, IntegerField, HiddenField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError, Optional

ALLOWED_EMAIL_DOMAINS = ['university.edu', 'uni.edu', 'gmail.com', 'yahoo.com', 'outlook.com']

UNIVERSITY_DEPARTMENTS = [
    ('Computer Engineering - Al-Nahrain University', 'Computer Engineering - Al-Nahrain University'),
]


def validate_password_strength(form, field):
    """
    Password policy:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit or special character
    """
    password = field.data or ''
    if len(password) < 8:
        raise ValidationError('Password must be at least 8 characters long.')
    if not re.search(r'[A-Z]', password):
        raise ValidationError('Password must contain at least one uppercase letter (A-Z).')
    if not re.search(r'[a-z]', password):
        raise ValidationError('Password must contain at least one lowercase letter (a-z).')
    if not re.search(r'[\d!@#$%^&*(),.?":{}|<>\-_]', password):
        raise ValidationError('Password must contain at least one number (0-9) or symbol.')


def validate_username_format(form, field):
    """Username format: letters, numbers, underscores only, 3-40 chars."""
    username = field.data or ''
    if not re.match(r'^[a-zA-Z0-9_.-]+$', username):
        raise ValidationError('Username can only contain letters, numbers, hyphens, and underscores.')


def validate_university_email(form, field):
    """Reject email addresses whose domain is not in the approved list."""
    email = (field.data or '').strip()
    if not email:
        return
    domain = email.rsplit('@', 1)[-1].lower()
    if domain not in ALLOWED_EMAIL_DOMAINS:
        raise ValidationError(
            'Email must use an approved domain (university.edu, uni.edu, gmail.com, yahoo.com, or outlook.com).'
        )


class LoginForm(FlaskForm):
    """Login form: username + password + remember-me."""
    username = StringField(
        'Username',
        validators=[DataRequired(message='Username is required.'), Length(min=2, max=80)],
        render_kw={'placeholder': 'Enter your username', 'autocomplete': 'username'},
    )
    password = PasswordField(
        'Password',
        validators=[DataRequired(message='Password is required.')],
        render_kw={'placeholder': 'Enter your password', 'autocomplete': 'current-password'},
    )
    remember = BooleanField('Remember me')
    submit = SubmitField('Sign In')


class ResetRequestForm(FlaskForm):
    """Request a password reset by entering the registered email address."""
    email = StringField(
        'University Email',
        validators=[
            DataRequired(message='Email address is required.'),
            Email(message='Please provide a valid email address.'),
            Length(max=120),
        ],
        render_kw={'placeholder': 'name@university.edu', 'autocomplete': 'email'},
    )
    submit = SubmitField('Send Reset Link')


class ResetPasswordForm(FlaskForm):
    """Set a new password after verifying the reset token."""
    password = PasswordField(
        'New Password',
        validators=[
            DataRequired(message='Password is required.'),
            validate_password_strength,
        ],
        render_kw={
            'placeholder': 'Min. 8 chars, 1 uppercase, 1 lowercase, 1 number/symbol',
            'autocomplete': 'new-password',
        },
    )
    confirm_password = PasswordField(
        'Confirm New Password',
        validators=[
            DataRequired(message='Please confirm your password.'),
            EqualTo('password', message='Passwords must match.'),
        ],
        render_kw={'placeholder': 'Re-enter your new password', 'autocomplete': 'new-password'},
    )
    submit = SubmitField('Set New Password')


class SignupForm(FlaskForm):
    """
    Staff registration request form.
    New accounts are always initialized with role='staff' and status='pending'.
    Role cannot be chosen here.
    """
    full_name = StringField(
        'Full Name',
        validators=[
            DataRequired(message='Full name is required.'),
            Length(min=2, max=120, message='Full name must be between 2 and 120 characters.'),
        ],
        render_kw={'placeholder': 'e.g. Dr. Sarah Al-Ahmad', 'autocomplete': 'name'},
    )
    username = StringField(
        'Username',
        validators=[
            DataRequired(message='Username is required.'),
            Length(min=3, max=80, message='Username must be between 3 and 80 characters.'),
            validate_username_format,
        ],
        render_kw={'placeholder': 'Choose a username (e.g. s_ahmad)', 'autocomplete': 'username'},
    )
    email = StringField(
        'University Email',
        validators=[
            DataRequired(message='Email address is required.'),
            Email(message='Please provide a valid university email address.'),
            Length(max=120),
            validate_university_email,
        ],
        render_kw={'placeholder': 'name@university.edu', 'autocomplete': 'email'},
    )
    profile_image = FileField(
        'Profile Image',
        validators=[FileAllowed(['png', 'jpg', 'jpeg', 'tiff'], 'Images only!')],
    )
    department = SelectField(
        'Department / Office',
        choices=UNIVERSITY_DEPARTMENTS,
        validators=[DataRequired(message='Please select your departmental affiliation.')],
    )
    password = PasswordField(
        'Password',
        validators=[
            DataRequired(message='Password is required.'),
            validate_password_strength,
        ],
        render_kw={
            'placeholder': 'Min. 8 chars, 1 uppercase, 1 lowercase, 1 number/symbol',
            'autocomplete': 'new-password',
            'id': 'signup-password',
        },
    )
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[
            DataRequired(message='Please confirm your password.'),
            EqualTo('password', message='Passwords must match.'),
        ],
        render_kw={'placeholder': 'Re-enter your password', 'autocomplete': 'new-password'},
    )
    captcha_answer = IntegerField(
        'Security Question',
        validators=[DataRequired(message='الرجاء الإجابة على السؤال.')],
        render_kw={'placeholder': 'Enter the answer', 'autocomplete': 'off'},
    )
    captcha_question = HiddenField()
    captcha_result = HiddenField()
    submit = SubmitField('Create Account')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.captcha_question.data or not self.captcha_result.data:
            a = random.randint(1, 9)
            b = random.randint(1, 9)
            self.captcha_question.data = f'{a} + {b}'
            self.captcha_result.data = str(a + b)

    def validate_captcha_answer(self, field):
        if field.data is None or str(field.data) != self.captcha_result.data:
            raise ValidationError('إجابة خاطئة، أنت تبدو كبوت')


class UserEditForm(FlaskForm):
    """Form used by Administrators to edit user role, department, status, and activation."""
    full_name = StringField(
        'Full Name',
        validators=[Length(max=120)],
    )
    role = SelectField(
        'Role',
        choices=[('staff', 'Staff'), ('admin', 'Admin')],
        validators=[DataRequired()],
    )
    department = SelectField(
        'Department',
        choices=UNIVERSITY_DEPARTMENTS,
    )
    status = SelectField(
        'Approval Status',
        choices=[
            ('pending', 'Pending Review'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        validators=[DataRequired()],
    )
    is_active = BooleanField('Active Account (enabled)')
    submit = SubmitField('Save Changes')


class DeleteUserForm(FlaskForm):
    """CSRF protection form for deleting user accounts."""
    submit = SubmitField('Delete User')


class RejectUserForm(FlaskForm):
    """CSRF protection form for rejecting user accounts."""
    submit = SubmitField('Reject User')


class ApproveUserForm(FlaskForm):
    """CSRF protection form for approving user accounts."""
    submit = SubmitField('Approve User')


class UpdateProfileForm(FlaskForm):
    """Allow the current user to update their name, profile image, and password."""
    full_name = StringField(
        'Full Name',
        validators=[
            DataRequired(message='Full name is required.'),
            Length(min=2, max=120, message='Full name must be between 2 and 120 characters.'),
        ],
        render_kw={'placeholder': 'Your full name', 'autocomplete': 'name'},
    )
    profile_image = FileField(
        'Profile Image',
        validators=[FileAllowed(['png', 'jpg', 'jpeg', 'tiff'], 'Images only!')],
    )
    new_password = PasswordField(
        'New Password (optional)',
        validators=[Optional(), validate_password_strength],
        render_kw={
            'placeholder': 'Leave blank to keep your current password',
            'autocomplete': 'new-password',
        },
    )
    submit = SubmitField('Save Changes')

