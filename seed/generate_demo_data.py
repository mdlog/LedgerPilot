"""Generate synthetic seed + demo invoices from ONE source of truth.

Emits, with perfectly consistent geometry:
  seed/invoices/<key>.svg          — the demo invoice image (viewBox 0 0 1000 1414)
  seed/replay/<key>.json           — RawExtraction (fields + 0-1000 bbox) for replay mode
  seed/vendors.json                — vendor master (bank on record, spend band)
  seed/purchase_orders.json        — PO ledger
  seed/demo_manifest.json          — one-click demo registry (ingest order matters)

All vendors/logos are fictional (no third-party trademarks — hackathon rule).
Run: python seed/generate_demo_data.py
"""
from __future__ import annotations

import json
from pathlib import Path

W, H = 1000, 1414
SEED = Path(__file__).resolve().parent
INV_DIR = SEED / "invoices"
REPLAY_DIR = SEED / "replay"

# fixed value boxes (pixels) — shared template so geometry is identical per invoice
LAYOUT: dict[str, tuple[int, int, int, int, int]] = {
    # key: (x, y, w, h, font_size)
    "vendor_name":   (60, 60, 560, 50, 34),
    "vendor_tax_id": (150, 150, 320, 34, 18),
    "bank_account":  (150, 192, 320, 34, 18),
    "currency":      (150, 234, 120, 34, 18),
    "invoice_number": (760, 150, 200, 34, 18),
    "invoice_date":  (760, 192, 200, 34, 18),
    "due_date":      (760, 234, 200, 34, 18),
    "po_number":     (760, 276, 200, 34, 18),
    "subtotal":      (740, 980, 220, 34, 20),
    "tax":           (740, 1022, 220, 34, 20),
    "total_amount":  (740, 1072, 220, 44, 26),
}
LABELS = {
    "vendor_tax_id": "Tax ID", "bank_account": "Bank Acct", "currency": "Currency",
    "invoice_number": "Invoice #", "invoice_date": "Date", "due_date": "Due",
    "po_number": "PO", "subtotal": "Subtotal", "tax": "Tax", "total_amount": "TOTAL",
}
LABEL_X = {"vendor_tax_id": 60, "bank_account": 60, "currency": 60,
           "invoice_number": 640, "invoice_date": 640, "due_date": 640,
           "po_number": 640, "subtotal": 600, "tax": 600, "total_amount": 600}
# line-item rows
LI_Y0, LI_DY = 470, 60
LI_COLS = {  # col: (x, w)
    "description": (60, 520), "qty": (590, 90), "unit_price": (690, 130), "amount": (840, 120),
}


def nb(x: int, y: int, w: int, h: int) -> list[float]:
    """pixel rect -> normalized 0-1000 [x0,y0,x1,y1]."""
    return [round(x / W * 1000, 1), round(y / H * 1000, 1),
            round((x + w) / W * 1000, 1), round((y + h) / H * 1000, 1)]


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def build(invoice: dict) -> tuple[str, dict]:
    """Return (svg_text, raw_extraction_dict) for one invoice."""
    fields = invoice["fields"]
    items = invoice["line_items"]
    messy = invoice.get("messy", False)

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           f'font-family="Helvetica, Arial, sans-serif">']
    bg = "#f7f6f2" if messy else "#ffffff"
    svg.append(f'<rect width="{W}" height="{H}" fill="{bg}"/>')
    svg.append(f'<rect x="20" y="20" width="{W-40}" height="{H-40}" fill="none" '
               f'stroke="#d8d8d8" stroke-width="2"/>')
    if messy:  # faux "scan" tint + skew stamp, axis-aligned text preserved
        svg.append('<rect width="1000" height="1414" fill="#000" opacity="0.015"/>')
        svg.append('<text x="500" y="720" font-size="120" fill="#c0392b" opacity="0.07" '
                   'text-anchor="middle" transform="rotate(-18 500 720)">RESUBMITTED</text>')
    svg.append('<text x="760" y="92" font-size="40" fill="#1f2a44" '
               'font-weight="bold">INVOICE</text>')

    raw_fields: dict[str, dict] = {}
    for key, (x, y, w, h, fs) in LAYOUT.items():
        val = fields.get(key, {}).get("value")
        conf = fields.get(key, {}).get("confidence", 0.95)
        if key in LABELS:
            svg.append(f'<text x="{LABEL_X[key]}" y="{y+h-10}" font-size="14" '
                       f'fill="#8a8a8a">{esc(LABELS[key])}</text>')
        weight = "bold" if key in ("vendor_name", "total_amount") else "normal"
        color = "#1f2a44" if key == "vendor_name" else "#222"
        svg.append(f'<text x="{x+6}" y="{y+h-10}" font-size="{fs}" fill="{color}" '
                   f'font-weight="{weight}">{esc(str(val)) if val is not None else ""}</text>')
        raw_fields[key] = {"value": val, "bbox_2d": nb(x, y, w, h),
                           "raw_text": val, "confidence": conf}

    # line-item table header
    svg.append(f'<line x1="60" y1="430" x2="960" y2="430" stroke="#1f2a44" stroke-width="2"/>')
    for col, (cx, cw) in LI_COLS.items():
        svg.append(f'<text x="{cx+4}" y="455" font-size="14" fill="#8a8a8a">{col}</text>')

    raw_items = []
    for i, it in enumerate(items):
        y = LI_Y0 + i * LI_DY
        for col, (cx, cw) in LI_COLS.items():
            v = it.get(col)
            txt = "" if v is None else (f"{v:,}" if isinstance(v, (int, float)) and col != "qty" else str(v))
            svg.append(f'<text x="{cx+4}" y="{y+22}" font-size="16" fill="#222">{esc(txt)}</text>')
        raw_items.append({
            "description": it.get("description"), "qty": it.get("qty"),
            "unit_price": it.get("unit_price"), "amount": it.get("amount"),
            "bbox_2d": nb(LI_COLS["description"][0], y, 900, 34),
        })
    svg.append('</svg>')

    raw = {"fields": raw_fields, "line_items": raw_items, "coord_space": "norm1000"}
    return "\n".join(svg), raw


# ── source of truth: 3 demo invoices ─────────────────────────────────────────
def F(value, confidence=0.96):
    return {"value": value, "confidence": confidence}


INVOICES = [
    {
        "key": "clean-en", "title": "Sumber Jaya Logistics — INV-2026-0512 (clean)",
        "fields": {
            "vendor_name": F("Sumber Jaya Logistics"),
            "vendor_tax_id": F("01.234.567.8-901.000"),
            "bank_account": F("1234567890"),
            "currency": F("IDR"),
            "invoice_number": F("INV-2026-0512"),
            "invoice_date": F("2026-06-10"),
            "due_date": F("2026-07-10"),
            "po_number": F("PO-7781"),
            "subtotal": F("12500000"),
            "tax": F("1375000"),
            "total_amount": F("13875000", 0.97),
        },
        "line_items": [
            {"description": "Freight forwarding Jakarta to Surabaya", "qty": 5,
             "unit_price": 1500000, "amount": 7500000},
            {"description": "Warehouse handling (per pallet)", "qty": 50,
             "unit_price": 100000, "amount": 5000000},
        ],
    },
    {
        "key": "multilingual-zh",
        "title": "广州宏盛贸易 — HS-2026-0098 (multilingual)",
        "fields": {
            "vendor_name": F("广州宏盛贸易有限公司"),
            "vendor_tax_id": F("91440101MA5", 0.45),   # low-confidence (blurry) -> REVIEW
            "bank_account": F("6225880100123456"),
            "currency": F("CNY"),
            "invoice_number": F("HS-2026-0098"),
            "invoice_date": F("2026-06-12"),
            "due_date": F("2026-07-12"),
            "po_number": F("PO-8842"),
            "subtotal": F("48000"),
            "tax": F("3120"),
            "total_amount": F("51120", 0.96),
        },
        "line_items": [
            {"description": "LED 面板灯 (LED panel light)", "qty": 200,
             "unit_price": 180, "amount": 36000},
            {"description": "驱动电源 (LED driver)", "qty": 200,
             "unit_price": 60, "amount": 12000},
        ],
    },
    {
        "key": "hard-fraud", "messy": True,
        "title": "Sumber Jaya Logistics — INV-2026-0512 (RESUBMITTED)",
        "fields": {
            "vendor_name": F("Sumber Jaya Logistics"),
            "vendor_tax_id": F("01.234.567.8-901.000"),
            "bank_account": F("9876543210", 0.95),       # DIFFERENT bank -> BANK_CHANGE
            "currency": F("IDR"),
            "invoice_number": F("INV-2026-0512"),         # SAME as clean-en -> DUPLICATE
            "invoice_date": F("2026-06-18"),
            "due_date": F("2026-07-18"),
            "po_number": F("PO-7781"),
            "subtotal": F("12500000"),
            "tax": F("1375000"),
            "total_amount": F("13875000", 0.96),          # SAME total -> DUPLICATE
        },
        "line_items": [
            {"description": "Freight forwarding Jakarta to Surabaya", "qty": 5,
             "unit_price": 1500000, "amount": 7500000},
            {"description": "Warehouse handling (per pallet)", "qty": 50,
             "unit_price": 100000, "amount": 5000000},
        ],
    },
]

VENDORS = [
    {"name": "Sumber Jaya Logistics", "tax_id": "01.234.567.8-901.000",
     "bank_account": "1234567890", "total_min": 5000000, "total_max": 20000000},
    {"name": "广州宏盛贸易有限公司", "tax_id": "91440101MA5XXXXX",
     "bank_account": "6225880100123456", "total_min": 20000, "total_max": 80000},
]
PURCHASE_ORDERS = [
    {"po_number": "PO-7781", "vendor": "Sumber Jaya Logistics", "total": 13875000,
     "currency": "IDR", "items": ["Freight forwarding", "Warehouse handling"]},
    {"po_number": "PO-8842", "vendor": "广州宏盛贸易有限公司", "total": 51120,
     "currency": "CNY", "items": ["LED panel light", "LED driver"]},
]


def main() -> None:
    INV_DIR.mkdir(parents=True, exist_ok=True)
    REPLAY_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for inv in INVOICES:
        svg, raw = build(inv)
        (INV_DIR / f"{inv['key']}.svg").write_text(svg, encoding="utf-8")
        (REPLAY_DIR / f"{inv['key']}.json").write_text(
            json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.append({"replay_key": inv["key"], "title": inv["title"],
                         "image": f"{inv['key']}.svg", "image_w": W, "image_h": H})
    (SEED / "demo_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    (SEED / "vendors.json").write_text(json.dumps(VENDORS, ensure_ascii=False, indent=2))
    (SEED / "purchase_orders.json").write_text(json.dumps(PURCHASE_ORDERS, ensure_ascii=False, indent=2))
    print(f"Generated {len(INVOICES)} invoices + seed into {SEED}")


if __name__ == "__main__":
    main()
