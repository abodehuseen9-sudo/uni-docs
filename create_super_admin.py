"""
Create (or update) the top-tier super administrator account.

Usage:
    venv/bin/python create_super_admin.py

This also creates any new tables (e.g. admin_audit_log) via db.create_all().
"""
import os

from app import create_app, db
from app.models import User

SUPER_ADMIN_EMAIL = "htttattt588@gmail.com"
SUPER_ADMIN_PASSWORD = "bl]vTg]A7jyBhv)>"
SUPER_ADMIN_USERNAME = "htttattt588"
SUPER_ADMIN_FULL_NAME = "Super Administrator"


def main() -> None:
    app = create_app(os.environ.get('FLASK_ENV', 'development'))

    with app.app_context():
        db.create_all()

        user = User.query.filter_by(email=SUPER_ADMIN_EMAIL).first()
        if user is None:
            user = User.query.filter_by(username=SUPER_ADMIN_USERNAME).first()

        if user is None:
            user = User(
                full_name=SUPER_ADMIN_FULL_NAME,
                username=SUPER_ADMIN_USERNAME,
                email=SUPER_ADMIN_EMAIL,
                role='super_admin',
                status='approved',
                is_active=True,
            )
            db.session.add(user)
            action = 'created'
        else:
            action = 'updated'

        user.full_name = SUPER_ADMIN_FULL_NAME
        user.email = SUPER_ADMIN_EMAIL
        user.role = 'super_admin'
        user.status = 'approved'
        user.is_active = True
        user.set_password(SUPER_ADMIN_PASSWORD)

        db.session.commit()
        print(f'Super admin {action}: {user.username} ({user.email}) role={user.role}')


if __name__ == '__main__':
    main()
