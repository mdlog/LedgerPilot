"""Database engine + session + seed loading."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine, select

from app.core.config import SEED_DIR, settings
from app.models import PurchaseOrder, Vendor

_connect_args = {"check_same_thread": False}
engine = create_engine(settings.database_url, echo=False, connect_args=_connect_args)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
    seed_reference_data()


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


def seed_reference_data() -> None:
    """Load synthetic vendors + POs once (idempotent)."""
    vendors_path = SEED_DIR / "vendors.json"
    pos_path = SEED_DIR / "purchase_orders.json"
    with Session(engine) as session:
        if session.exec(select(Vendor)).first():
            return  # already seeded
        if vendors_path.exists():
            for v in json.loads(Path(vendors_path).read_text()):
                session.add(Vendor(**v))
        if pos_path.exists():
            for p in json.loads(Path(pos_path).read_text()):
                session.add(PurchaseOrder(**p))
        session.commit()
