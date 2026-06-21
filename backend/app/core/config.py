"""Centralised configuration.

This file is also the canonical "code file demonstrating use of Qwen models on
Qwen Cloud / Alibaba Cloud" referenced by the hackathon proof-of-deployment
requirement: it pins the DashScope (Qwen Cloud) endpoint and the exact model IDs.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo paths -----------------------------------------------------------------
BACKEND_DIR = Path(__file__).resolve().parents[2]      # .../backend
REPO_ROOT = BACKEND_DIR.parent                          # repo root
SEED_DIR = REPO_ROOT / "seed"
REPLAY_DIR = SEED_DIR / "replay"                        # cached extractions
INVOICE_DIR = SEED_DIR / "invoices"                     # demo invoice images (SVG)
VAR_DIR = BACKEND_DIR / "var"                           # runtime data (db, uploads)
UPLOAD_DIR = VAR_DIR / "uploads"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="", extra="ignore", case_sensitive=False
    )

    # Run mode
    ledgerpilot_mode: str = "replay"          # "replay" | "live"

    # Qwen Cloud / DashScope
    dashscope_api_key: str = ""
    dashscope_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"

    # Model IDs (verified on DashScope International, 2026-06)
    vl_model_primary: str = "qwen3-vl-plus"
    vl_model_flash: str = "qwen3-vl-flash"
    ocr_model: str = "qwen-vl-ocr"
    text_model: str = "qwen-plus"
    decision_use_thinking: bool = True

    # Storage
    database_url: str = "sqlite:///./var/ledgerpilot.db"

    # CORS
    frontend_origin: str = "http://localhost:5173"

    # ── Confidence gating thresholds (see docs/00-audit-summary.md §3.4) ──
    threshold_auto: float = 0.90       # >= auto-accept (if no flag)
    threshold_review: float = 0.70     # [review, auto) -> HITL
    threshold_critical: float = 0.95   # critical fields must clear this
    critical_fields: tuple[str, ...] = (
        "total_amount",
        "bank_account",
        "vendor_name",
        "invoice_number",
    )

    # Confidence derivation weights (free/deterministic signals only;
    # the paid cross-check signal was dropped to protect the $40 voucher).
    w_self_report: float = 0.40
    w_format_validity: float = 0.35
    w_arithmetic: float = 0.15
    w_bbox_sanity: float = 0.10

    @property
    def is_live(self) -> bool:
        return self.ledgerpilot_mode.lower() == "live" and bool(self.dashscope_api_key)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    VAR_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return s


settings = get_settings()
