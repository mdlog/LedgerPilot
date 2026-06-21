"""End-to-end smoke test of the closed loop in replay mode.

Verifies the three demo invoices produce the intended decisions:
  clean-en        -> AUTO_APPROVE -> POSTED
  multilingual-zh -> NEEDS_REVIEW (one low-confidence field) -> approve -> POSTED
  hard-fraud      -> NEEDS_REVIEW with DUPLICATE + BANK_CHANGE criticals
"""
import os

os.environ.setdefault("LEDGERPILOT_MODE", "replay")
os.environ.setdefault("LEDGERPILOT_MCP_INPROC", "1")  # no subprocess in CI

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def _ingest(key: str) -> dict:
    r = client.post(f"/api/demos/{key}")
    assert r.status_code == 200, r.text
    return r.json()


def test_closed_loop():
    assert client.get("/health").json()["mode"] == "replay"

    clean = _ingest("clean-en")
    assert clean["decision"] == "AUTO_APPROVE"
    assert clean["status"] == "POSTED"
    assert clean["transaction_id"], "auto-approved invoice should be posted to ERP"

    ml = _ingest("multilingual-zh")
    assert ml["decision"] == "NEEDS_REVIEW"
    review_fields = [f for f in ml["fields"] if f["status"] == "REVIEW"]
    assert any(f["key"] == "vendor_tax_id" for f in review_fields)

    fraud = _ingest("hard-fraud")
    assert fraud["decision"] == "NEEDS_REVIEW"
    flag_types = {f["type"] for f in fraud["flags"]}
    assert "DUPLICATE" in flag_types
    assert "BANK_CHANGE" in flag_types
    blocked = {f["key"] for f in fraud["fields"] if f["status"] == "BLOCK"}
    assert "bank_account" in blocked

    # approve the multilingual one -> posts via MCP
    dec = client.post(f"/api/approvals/{ml['id']}/decision",
                      json={"action": "edit_approve",
                            "field_corrections": [{"key": "vendor_tax_id",
                                                   "corrected_value": "91440101MA5ABCDE"}]})
    assert dec.status_code == 200, dec.text
    assert dec.json()["status"] == "POSTED"

    # overlay + audit + stats
    ov = client.get(f"/api/documents/{fraud['id']}/overlay").json()
    assert ov["boxes"] and ov["image_w"] == 1000
    audit = client.get(f"/api/audit/{clean['id']}").json()
    assert any(a["action"] == "post_to_erp" for a in audit)
    stats = client.get("/api/stats").json()
    assert stats["total"] == 3 and stats["errors_caught"] >= 2


if __name__ == "__main__":
    test_closed_loop()
    print("SMOKE OK")
