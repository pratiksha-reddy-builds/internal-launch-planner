"""Newsroom API.

Start with: cd backend && .venv/bin/uvicorn main:app --port 8000
"""

from fastapi import FastAPI

app = FastAPI(title="Newsroom API")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "newsroom"}
