#!/usr/bin/env python3
"""
reset_password.py
-----------------
Administrative utility to reset a user's password, activate their account (is_active=1),
and approve their status (status='approved').

Synchronizes changes to both MySQL and SQLite so the user can log in regardless
of which database backend is active.

Usage:
    python reset_password.py <username> <new_password>

Examples:
    python reset_password.py 3bod admin123
    python reset_password.py admin admin123
"""
import sys
import os
import sqlite3
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
env_file = os.path.join(basedir, '.env')
if os.path.exists(env_file):
    load_dotenv(env_file, override=True)


def update_mysql(username: str, password_hash: str):
    """Attempt to update user in MySQL database."""
    db_url = os.environ.get('DATABASE_URL', '')
    user = 'uni_user'
    password = 'YourPassword123'
    host = 'localhost'
    database = 'university_docs'

    try:
        conn = pymysql.connect(host=host, user=user, password=password, database=database)
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE users 
                SET password_hash = %s, is_active = 1, status = 'approved', role = 'admin'
                WHERE username = %s
            """, (password_hash, username))
            rows = cur.rowcount
            conn.commit()
            if rows > 0:
                print(f"  ✓ Updated in MySQL database ({database}.users): {rows} row(s)")
            else:
                print(f"  ℹ User '{username}' not found in MySQL table.")
        conn.close()
        return True
    except Exception as e:
        print(f"  ⚠ Could not update MySQL ({e})")
        return False


def update_sqlite(username: str, password_hash: str):
    """Attempt to update user in SQLite database if file exists."""
    possible_paths = [
        os.path.join(basedir, 'instance', 'university_docs.db'),
        os.path.join(basedir, 'university_docs.db'),
    ]
    updated_any = False
    for sqlite_path in possible_paths:
        if os.path.exists(sqlite_path):
            try:
                conn = sqlite3.connect(sqlite_path)
                cur = conn.cursor()
                cur.execute("""
                    UPDATE users 
                    SET password_hash = ?, is_active = 1, status = 'approved', role = 'admin'
                    WHERE username = ?
                """, (password_hash, username))
                rows = cur.rowcount
                conn.commit()
                conn.close()
                if rows > 0:
                    print(f"  ✓ Updated in SQLite database ({sqlite_path}): {rows} row(s)")
                    updated_any = True
            except Exception as e:
                print(f"  ⚠ Could not update SQLite at {sqlite_path}: {e}")
    return updated_any


def reset_password(username: str, new_password: str):
    if not username or not new_password:
        print("❌ Error: Username and new_password are required.")
        print("Usage: python reset_password.py <username> <new_password>")
        sys.exit(1)

    print("=" * 60)
    print(f"RESETTING PASSWORD FOR USER: '{username}'")
    print("=" * 60)

    new_hash = generate_password_hash(new_password)

    # 1. Update in MySQL
    updated_mysql = update_mysql(username, new_hash)

    # 2. Update in SQLite
    updated_sqlite = update_sqlite(username, new_hash)

    print("\n✅ Password reset process finished!")
    print(f"Username:     {username}")
    print(f"New Password: {new_password}")
    print(f"Account State: is_active = 1, status = 'approved', role = 'admin'")
    print("=" * 60)
    print("👉 If your Flask server was already running, please restart it:")
    print("   1. In the terminal running Flask: Press Ctrl+C")
    print("   2. Run: python run.py")
    print("   3. Refresh the login page in your browser and log in with your credentials.")
    print("=" * 60)


if __name__ == '__main__':
    if len(sys.argv) >= 3:
        u_arg = sys.argv[1].strip()
        p_arg = sys.argv[2].strip()
    elif len(sys.argv) == 2 and sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0)
    else:
        print("--- University Document System Password Reset ---")
        u_arg = input("Enter username: ").strip()
        p_arg = input("Enter new password: ").strip()

    reset_password(u_arg, p_arg)
