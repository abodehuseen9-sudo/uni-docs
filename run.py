"""
Application entry point.
Run with: python run.py  (development)
         gunicorn run:app  (production)
"""
import os
from app import create_app

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
