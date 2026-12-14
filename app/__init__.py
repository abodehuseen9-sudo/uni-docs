"""
Application factory for the University Document Management System.
"""
import os
from flask import Flask, send_from_directory, current_app
from .config import config
from .extensions import db, login_manager, migrate, csrf, mail


def create_app(config_name: str = 'default') -> Flask:
    """
    Create and configure the Flask application.

    Args:
        config_name: Key into the ``config`` dict ('development', 'testing', 'production').

    Returns:
        Configured Flask application instance.
    """
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Ensure upload folder exists at startup
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # ------------------------------------------------------------------ #
    # Initialize extensions
    # ------------------------------------------------------------------ #
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    mail.init_app(app)

    # Flask-Login settings
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    # ------------------------------------------------------------------ #
    # Register blueprints
    # ------------------------------------------------------------------ #
    from .auth import auth_bp
    from .documents import documents_bp
    from .generation import generation_bp
    from .archive import archive_bp
    from .workflow import workflow_bp
    from .dashboard import dashboard_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(documents_bp, url_prefix='/documents')
    app.register_blueprint(generation_bp, url_prefix='/generation')
    app.register_blueprint(archive_bp, url_prefix='/archive')
    app.register_blueprint(workflow_bp, url_prefix='/workflow')
    app.register_blueprint(dashboard_bp)

    # ------------------------------------------------------------------ #
    # Register error handlers
    # ------------------------------------------------------------------ #
    from .errors import register_error_handlers
    register_error_handlers(app)

    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

    return app
