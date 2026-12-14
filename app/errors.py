"""
Error handlers for 403, 404, and 500 HTTP errors.
"""
from flask import render_template


def register_error_handlers(app):
    """Register all HTTP error handlers on *app*."""

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template('errors/500.html'), 500
