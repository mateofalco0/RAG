"""
Vercel's Python runtime looks for a file at api/index.py exposing an
ASGI/WSGI `app`. We just re-export the FastAPI app we already built in
app/main.py, so there is only one place that actually defines routes.
"""

from app.main import app

__all__ = ["app"]
