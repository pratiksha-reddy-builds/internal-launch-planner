"""Newsroom API entry point.

Start with: cd backend && .venv/bin/uvicorn main:app --port 8000
"""

from newsroom.api import create_app

app = create_app()
