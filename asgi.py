"""
ASGI application entry point for FastAPI
This provides WSGI compatibility for Gunicorn
"""
from app import app

# For ASGI compatibility
application = app

# Also expose as 'app' for consistency
__all__ = ['app', 'application']