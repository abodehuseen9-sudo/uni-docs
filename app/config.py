"""
Configuration classes for the University Document Management System.
Supports development, testing, and production environments via environment variables.
"""
import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
env_path = os.path.join(basedir, '.env')
if os.path.exists(env_path):
    load_dotenv(env_path, override=True)
else:
    load_dotenv()


class Config:
    """Base configuration with defaults."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'fallback-secret-key-change-me')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'sqlite:///university_docs.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_SESSION_OPTIONS = {'expire_on_commit': False}
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))
    _raw_upload = os.environ.get('UPLOAD_FOLDER', 'data/uploads')
    UPLOAD_FOLDER = _raw_upload if os.path.isabs(_raw_upload) else os.path.join(basedir, _raw_upload)
    MODEL_PATH = os.environ.get('MODEL_PATH', os.path.join(basedir, 'ml', 'model.joblib'))
    TESSERACT_CMD = os.environ.get('TESSERACT_CMD', '/usr/bin/tesseract')
    OCR_LANGUAGES = os.environ.get('OCR_LANGUAGES', 'ara+eng')
    WTF_CSRF_ENABLED = True
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc', 'png', 'jpg', 'jpeg', 'tiff'}

    # Flask-Mail (SMTP) settings
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME')


class DevelopmentConfig(Config):
    """Development configuration with debug mode enabled."""
    DEBUG = True


class TestingConfig(Config):
    """Testing configuration uses in-memory SQLite and disables CSRF."""
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    MAIL_SUPPRESS_SEND = True
    MAIL_DEFAULT_SENDER = 'test@example.com'


class ProductionConfig(Config):
    """Production configuration with debug disabled."""
    DEBUG = False


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
