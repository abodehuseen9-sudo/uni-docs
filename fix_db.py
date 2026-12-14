from app import create_app, db
from sqlalchemy import text

app = create_app()
with app.app_context():
    try:
        # إضافة عمود الموظف المسؤول (assigned_user_id)
        db.session.execute(text("ALTER TABLE documents ADD COLUMN assigned_user_id INT NULL;"))
 
        db.session.commit()
        print("✅ Column 'assigned_user_id' added successfully to MySQL!")
    except Exception as e:
        print(f"⚠️ Note (maybe column already exists): {e}")