"""LedgerPilot FastAPI application entrypoint.

Run (dev):   uvicorn app.main:app --reload --port 8000
Run (prod):  uvicorn app.main:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.routes import router
from app.core.config import INVOICE_DIR, UPLOAD_DIR, settings
from app.db import init_db


def create_app() -> FastAPI:
    app = FastAPI(title="LedgerPilot API", version=__version__,
                  description="Vision-grounded, confidence-gated autonomous AP agent.")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin, "http://localhost:5173",
                       "http://127.0.0.1:5173"],
        allow_methods=["*"], allow_headers=["*"], allow_credentials=True,
    )

    INVOICE_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/static/invoices", StaticFiles(directory=str(INVOICE_DIR)), name="invoices")
    app.mount("/static/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

    # Create tables + load seed data at startup (idempotent).
    init_db()

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "version": __version__,
                "mode": "live" if settings.is_live else "replay"}

    app.include_router(router, prefix="/api")
    return app


app = create_app()
