"""Deterministic synthetic invoice dataset generator for the LedgerPilot eval harness.

Emits 25 labeled fixtures into eval/dataset/*.json. Each fixture is:

    {
      "key": "INV-001",
      "extracted":     <RawExtraction dict, bbox in 0-1000 norm space>,
      "ground_truth":  {field_key: correct_value}
    }

Design contract (so derived confidence CORRELATES with correctness):
  * ~70% of all emitted fields are CORRECT and carry HIGH model self-confidence.
  * ~30% are deliberately WRONG extractions (typo'd amounts, mis-read dates,
    swapped digits, missing bank digits, OCR confusions). Their self-confidence
    is graded so empirical accuracy per confidence bucket rises monotonically:
       - a few "confident mistakes"  -> 0.90-0.95 band  (keeps auto-precision honest)
       - many mid-confidence errors  -> 0.70-0.90 band
       - the worst (also malformed)  -> <0.70 band
    A handful of CORRECT fields are emitted at lower self-confidence so the
    middle buckets contain both right and wrong answers (a real gradient, not a
    cliff).

How self-confidence maps to derived confidence (free signals only), for a
well-formed field with a sane bbox:
    conf ~= 0.40 * self_report + 0.60
so self_report 0.93-0.99 -> ~0.97-1.00 (>=0.95 bucket),
   self_report 0.75-0.86 -> ~0.90-0.94 (0.90-0.95 bucket),
   self_report 0.45-0.70 -> ~0.78-0.88 (0.70-0.90 bucket).
A "bad" shape (off-page / sliver bbox) drops bbox_sanity to ~0.2 and pushes the
field into the <0.70 bucket. This is exactly how run_eval.py buckets fields, so
the cells below are authored to land where intended.

No randomness: every value below is hand-authored, so re-running is byte-stable
(sort_keys + fixed indent). Reuses app.schemas only for validation.

Run:  PYTHONPATH=. python eval/make_dataset.py
"""
from __future__ import annotations

import json
from pathlib import Path

from app.schemas import INVOICE_FIELDS, RawExtraction

DATASET_DIR = Path(__file__).resolve().parent / "dataset"

GOOD_BBOX = {
    "vendor_name":   [80, 40, 520, 90],
    "vendor_tax_id": [80, 100, 360, 135],
    "invoice_number":[640, 40, 940, 80],
    "invoice_date":  [640, 100, 940, 140],
    "due_date":      [640, 150, 940, 190],
    "po_number":     [640, 200, 940, 240],
    "currency":      [80, 150, 200, 185],
    "subtotal":      [700, 700, 940, 740],
    "tax":           [700, 750, 940, 790],
    "total_amount":  [700, 810, 940, 860],
    "bank_account":  [80, 900, 520, 940],
}
# Broken boxes for shape="bad" cells (off-page / inverted / sliver) -> bbox_sanity drops.
BAD_BBOX = {
    "vendor_name":   [0, 0, 0, 0],
    "vendor_tax_id": [80, 100, 80, 135],
    "invoice_number":[1100, 40, 1300, 80],
    "invoice_date":  [640, 140, 940, 100],
    "due_date":      [640, 190, 940, 150],
    "po_number":     [-10, 200, 940, 240],
    "currency":      [80, 150, 81, 151],
    "subtotal":      [700, 700, 701, 701],
    "tax":           [700, 750, 700, 790],
    "total_amount":  [700, 810, 1200, 860],
    "bank_account":  [80, 900, 80, 940],
}


def C(value: str, conf: float):
    """Correct cell (extracted == ground_truth)."""
    return {"_status": "correct", "value": value, "confidence": conf, "shape": "ok"}


def W(value: str, conf: float, shape: str = "ok"):
    """Wrong cell (extracted != ground_truth)."""
    return {"_status": "wrong", "value": value, "confidence": conf, "shape": shape}


# ── 25 fixtures. field_key -> (cell, ground_truth_value). ─────────────────────
# Multilingual values: Indonesian (Rp / Bahasa), Chinese (CNY), plus European
# vendors. All vendor names are fictional. Errors are realistic OCR/VL mistakes:
# transposed digits, O/0 confusion, dropped/extra digits, swapped date parts,
# truncated bank numbers. ~30% of cells are wrong, graded across confidence bands.
FIXTURES: list[dict] = [
    # 1 — clean US invoice, all correct (anchors the >=0.95 / high-accuracy bucket)
    {"key": "INV-001", "fields": {
        "vendor_name":   (C("Northwind Office Supplies LLC", 0.98), "Northwind Office Supplies LLC"),
        "vendor_tax_id": (C("US-48-2910037", 0.97), "US-48-2910037"),
        "invoice_number":(C("NW-2026-00417", 0.98), "NW-2026-00417"),
        "invoice_date":  (C("2026-05-12", 0.97), "2026-05-12"),
        "due_date":      (C("2026-06-11", 0.96), "2026-06-11"),
        "po_number":     (C("PO-77821", 0.95), "PO-77821"),
        "currency":      (C("USD", 0.99), "USD"),
        "subtotal":      (C("4200.00", 0.97), "4200.00"),
        "tax":           (W("29.40", 0.52, shape="bad"), "294.00"),  # dropped a zero -> breaks arithmetic
        "total_amount":  (C("4494.00", 0.98), "4494.00"),
        "bank_account":  (W("US64-BOFA-0491-7723", 0.66), "US64-BOFA-0419-7723"),
    }, "line_items": [{"description": "A4 paper 80gsm", "qty": 60, "unit_price": 35.0, "amount": 2100.0},
                      {"description": "Toner cartridge", "qty": 7, "unit_price": 300.0, "amount": 2100.0}]},

    # 2 — Indonesian; wrong tax_id, wrong po, wrong total (bad)
    {"key": "INV-002", "fields": {
        "vendor_name":   (C("PT Sumber Cahaya Abadi", 0.98), "PT Sumber Cahaya Abadi"),
        "vendor_tax_id": (W("01.234.576.8-901.000", 0.62), "01.234.567.8-901.000"),
        "invoice_number":(C("SCA/2026/0152", 0.97), "SCA/2026/0152"),
        "invoice_date":  (C("2026-04-03", 0.96), "2026-04-03"),
        "due_date":      (C("2026-05-03", 0.55), "2026-05-03"),  # correct but unsure -> 0.70-0.90
        "po_number":     (W("PO-IDN-3931", 0.58), "PO-IDN-3391"),
        "currency":      (C("IDR", 0.98), "IDR"),
        "subtotal":      (C("12500000.00", 0.96), "12500000.00"),
        "tax":           (C("1375000.00", 0.95), "1375000.00"),
        "total_amount":  (W("13785000.00", 0.62, shape="bad"), "13875000.00"),
        "bank_account":  (C("BCA-2740-559001", 0.96), "BCA-2740-559001"),
    }, "line_items": [{"description": "Kursi kantor ergonomis", "qty": 25, "unit_price": 500000.0, "amount": 12500000.0}]},

    # 3 — Chinese; wrong invoice_date, wrong bank, wrong po
    {"key": "INV-003", "fields": {
        "vendor_name":   (C("上海恒通物流有限公司", 0.97), "上海恒通物流有限公司"),
        "vendor_tax_id": (C("91310000MA1FL2K3X7", 0.95), "91310000MA1FL2K3X7"),
        "invoice_number":(C("HT-2026-008842", 0.97), "HT-2026-008842"),
        "invoice_date":  (W("2026-07-03", 0.61), "2026-03-07"),
        "due_date":      (C("2026-04-06", 0.80), "2026-04-06"),
        "po_number":     (W("CN-PO-51520", 0.60), "CN-PO-55120"),
        "currency":      (C("CNY", 0.98), "CNY"),
        "subtotal":      (C("88000.00", 0.96), "88000.00"),
        "tax":           (C("11440.00", 0.95), "11440.00"),
        "total_amount":  (C("99440.00", 0.97), "99440.00"),
        "bank_account":  (W("ICBC-6222-0210-3389-117", 0.66), "ICBC-6222-0210-3398-117"),
    }, "line_items": [{"description": "国内干线运输", "qty": 1, "unit_price": 88000.0, "amount": 88000.0}]},

    # 4 — EUR; truncated bank (bad), wrong subtotal, confident-mistake due_date
    {"key": "INV-004", "fields": {
        "vendor_name":   (C("Meridian Print & Design GmbH", 0.98), "Meridian Print & Design GmbH"),
        "vendor_tax_id": (C("DE-2278-44190", 0.96), "DE-2278-44190"),
        "invoice_number":(C("MPD-2026-0931", 0.97), "MPD-2026-0931"),
        "invoice_date":  (C("2026-05-29", 0.96), "2026-05-29"),
        "due_date":      (W("2026-06-29", 0.86), "2026-06-28"),
        "po_number":     (C("PO-EU-1180", 0.94), "PO-EU-1180"),
        "currency":      (C("EUR", 0.98), "EUR"),
        "subtotal":      (W("3060.00", 0.55), "3600.00"),
        "tax":           (C("684.00", 0.95), "684.00"),
        "total_amount":  (C("4284.00", 0.97), "4284.00"),
        "bank_account":  (W("DE89-3704-0044", 0.44, shape="bad"), "DE89-3704-0044-0532-0130-00"),
    }, "line_items": [{"description": "Brochure A5 full colour", "qty": 1200, "unit_price": 3.0, "amount": 3600.0}]},

    # 5 — EUR; wrong invoice_number, wrong tax, wrong bank
    {"key": "INV-005", "fields": {
        "vendor_name":   (C("Helvetica Components SA", 0.98), "Helvetica Components SA"),
        "vendor_tax_id": (C("CHE-114.880.221", 0.96), "CHE-114.880.221"),
        "invoice_number":(W("HC-2026-7714", 0.64), "HC-2026-7741"),
        "invoice_date":  (C("2026-02-18", 0.97), "2026-02-18"),
        "due_date":      (C("2026-03-20", 0.96), "2026-03-20"),
        "po_number":     (W("PO-CH-2240", 0.59), "PO-CH-2204"),
        "currency":      (C("EUR", 0.99), "EUR"),
        "subtotal":      (W("15080.00", 0.57), "15800.00"),
        "tax":           (W("1246.00", 0.58, shape="bad"), "1264.00"),
        "total_amount":  (C("17064.00", 0.98), "17064.00"),
        "bank_account":  (W("CH93-0076-2011-6283-5295-7", 0.67), "CH93-0076-2011-6238-5295-7"),
    }, "line_items": [{"description": "Aluminium bracket", "qty": 400, "unit_price": 22.0, "amount": 8800.0},
                      {"description": "Steel pin", "qty": 700, "unit_price": 10.0, "amount": 7000.0}]},

    # 6 — Indonesian; wrong tax_id, wrong invoice_number (O/0), wrong tax (bad)
    {"key": "INV-006", "fields": {
        "vendor_name":   (C("CV Mitra Teknik Nusantara", 0.97), "CV Mitra Teknik Nusantara"),
        "vendor_tax_id": (W("02.998.101.4-432.000", 0.63), "02.998.110.4-432.000"),
        "invoice_number":(W("MTN-2O26-0044", 0.69), "MTN-2026-0044"),
        "invoice_date":  (C("2026-01-22", 0.96), "2026-01-22"),
        "due_date":      (C("2026-02-21", 0.95), "2026-02-21"),
        "po_number":     (C("PO-IDN-7714", 0.93), "PO-IDN-7714"),
        "currency":      (C("IDR", 0.98), "IDR"),
        "subtotal":      (C("7800000.00", 0.96), "7800000.00"),
        "tax":           (W("85800.00", 0.50, shape="bad"), "858000.00"),  # dropped a zero -> breaks arithmetic
        "total_amount":  (C("8658000.00", 0.94), "8658000.00"),
        "bank_account":  (C("Mandiri-1370-0099-2231", 0.95), "Mandiri-1370-0099-2231"),
    }, "line_items": [{"description": "Jasa instalasi listrik", "qty": 1, "unit_price": 7800000.0, "amount": 7800000.0}]},

    # 7 — GBP; wrong tax_id, correct-but-unsure po (mid), all else correct
    {"key": "INV-007", "fields": {
        "vendor_name":   (C("Pennine Logistics Ltd", 0.98), "Pennine Logistics Ltd"),
        "vendor_tax_id": (W("GB-382-7714-09", 0.66), "GB-382-7741-09"),
        "invoice_number":(C("PEN-2026-04419", 0.98), "PEN-2026-04419"),
        "invoice_date":  (W("2026-06-10", 0.62), "2026-06-01"),
        "due_date":      (C("2026-07-01", 0.96), "2026-07-01"),
        "po_number":     (C("PO-UK-9930", 0.50), "PO-UK-9930"),  # correct, unsure -> 0.70-0.90
        "currency":      (C("GBP", 0.99), "GBP"),
        "subtotal":      (C("2400.00", 0.97), "2400.00"),
        "tax":           (C("480.00", 0.96), "480.00"),
        "total_amount":  (C("2880.00", 0.98), "2880.00"),
        "bank_account":  (C("GB29-NWBK-6016-1331-9268-19", 0.96), "GB29-NWBK-6016-1331-9268-19"),
    }, "line_items": [{"description": "Pallet delivery (national)", "qty": 16, "unit_price": 150.0, "amount": 2400.0}]},

    # 8 — Chinese; wrong due_date, wrong po, wrong total (dropped digit, bad)
    {"key": "INV-008", "fields": {
        "vendor_name":   (C("深圳市锐捷电子科技有限公司", 0.97), "深圳市锐捷电子科技有限公司"),
        "vendor_tax_id": (C("91440300MA5DGT99X1", 0.95), "91440300MA5DGT99X1"),
        "invoice_number":(C("RJ-2026-013307", 0.97), "RJ-2026-013307"),
        "invoice_date":  (C("2026-03-15", 0.96), "2026-03-15"),
        "due_date":      (W("2026-04-04", 0.63), "2026-04-14"),
        "po_number":     (W("CN-PO-88120", 0.59), "CN-PO-88210"),
        "currency":      (C("CNY", 0.98), "CNY"),
        "subtotal":      (C("256000.00", 0.96), "256000.00"),
        "tax":           (C("33280.00", 0.95), "33280.00"),
        "total_amount":  (W("28928.00", 0.55, shape="bad"), "289280.00"),
        "bank_account":  (W("CCB-6217-0021-8874-3320", 0.66), "CCB-6217-0021-8847-3320"),
    }, "line_items": [{"description": "工业交换机 24口", "qty": 80, "unit_price": 3200.0, "amount": 256000.0}]},

    # 9 — USD; wrong subtotal, wrong po, all else correct
    {"key": "INV-009", "fields": {
        "vendor_name":   (C("Cascade Cloud Services Inc", 0.98), "Cascade Cloud Services Inc"),
        "vendor_tax_id": (C("US-91-3380124", 0.96), "US-91-3380124"),
        "invoice_number":(C("CCS-2026-22019", 0.98), "CCS-2026-22019"),
        "invoice_date":  (C("2026-05-01", 0.97), "2026-05-01"),
        "due_date":      (C("2026-05-31", 0.96), "2026-05-31"),
        "po_number":     (W("PO-45402", 0.60), "PO-44502"),
        "currency":      (C("USD", 0.99), "USD"),
        "subtotal":      (W("9900.00", 0.57, shape="bad"), "9000.00"),
        "tax":           (C("0.00", 0.95), "0.00"),
        "total_amount":  (C("9000.00", 0.98), "9000.00"),
        "bank_account":  (C("US21-WFBK-3301-8841", 0.96), "US21-WFBK-3301-8841"),
    }, "line_items": [{"description": "Compute reserved instance (mo)", "qty": 1, "unit_price": 9000.0, "amount": 9000.0}]},

    # 10 — Indonesian; wrong tax_id, wrong invoice_date, confident-mistake bank
    {"key": "INV-010", "fields": {
        "vendor_name":   (C("PT Andalan Pangan Sejahtera", 0.98), "PT Andalan Pangan Sejahtera"),
        "vendor_tax_id": (W("04.515.220.7-019.000", 0.62), "04.551.220.7-019.000"),
        "invoice_number":(C("APS-2026-0771", 0.97), "APS-2026-0771"),
        "invoice_date":  (W("2026-02-19", 0.62), "2026-02-09"),
        "due_date":      (C("2026-03-11", 0.95), "2026-03-11"),
        "po_number":     (C("PO-IDN-2208", 0.94), "PO-IDN-2208"),
        "currency":      (C("IDR", 0.98), "IDR"),
        "subtotal":      (C("45000000.00", 0.96), "45000000.00"),
        "tax":           (C("4950000.00", 0.95), "4950000.00"),
        "total_amount":  (C("49950000.00", 0.97), "49950000.00"),
        "bank_account":  (W("BNI-0455-7718-2200", 0.91), "BNI-0455-7781-2200"),  # confident mistake -> 0.90-0.95
    }, "line_items": [{"description": "Beras premium 25kg", "qty": 600, "unit_price": 75000.0, "amount": 45000000.0}]},

    # 11 — EUR; wrong invoice_number, wrong subtotal, all else correct
    {"key": "INV-011", "fields": {
        "vendor_name":   (C("Borealis Furniture Oy", 0.98), "Borealis Furniture Oy"),
        "vendor_tax_id": (C("FI-2887441-2", 0.96), "FI-2887441-2"),
        "invoice_number":(W("BFO-2026-3381", 0.65), "BFO-2026-3318"),
        "invoice_date":  (C("2026-04-21", 0.97), "2026-04-21"),
        "due_date":      (C("2026-05-21", 0.96), "2026-05-21"),
        "po_number":     (C("PO-FI-6610", 0.95), "PO-FI-6610"),
        "currency":      (C("EUR", 0.99), "EUR"),
        "subtotal":      (W("11020.00", 0.56, shape="bad"), "11200.00"),
        "tax":           (C("2688.00", 0.96), "2688.00"),
        "total_amount":  (C("13888.00", 0.98), "13888.00"),
        "bank_account":  (W("FI21-1234-5600-0070-85", 0.65), "FI21-1234-5600-0007-85"),
    }, "line_items": [{"description": "Conference table oak", "qty": 8, "unit_price": 1400.0, "amount": 11200.0}]},

    # 12 — USD; wrong vendor_name (OCR), wrong po, wrong subtotal
    {"key": "INV-012", "fields": {
        "vendor_name":   (W("Status Datalink Corp", 0.68), "Stratus Datalink Corp"),
        "vendor_tax_id": (C("US-55-2049913", 0.96), "US-55-2049913"),
        "invoice_number":(C("SDC-2026-90017", 0.97), "SDC-2026-90017"),
        "invoice_date":  (C("2026-06-05", 0.96), "2026-06-05"),
        "due_date":      (C("2026-07-05", 0.95), "2026-07-05"),
        "po_number":     (W("PO-39314", 0.57), "PO-33914"),
        "currency":      (C("USD", 0.98), "USD"),
        "subtotal":      (W("6030.00", 0.50, shape="bad"), "6300.00"),
        "tax":           (C("441.00", 0.95), "441.00"),
        "total_amount":  (C("6741.00", 0.94), "6741.00"),
        "bank_account":  (C("US77-CHAS-2218-9043", 0.95), "US77-CHAS-2218-9043"),
    }, "line_items": [{"description": "Fiber patch panel 48p", "qty": 18, "unit_price": 350.0, "amount": 6300.0}]},

    # 13 — Chinese; wrong tax_id, wrong due_date, all else correct
    {"key": "INV-013", "fields": {
        "vendor_name":   (C("北京华信咨询有限公司", 0.98), "北京华信咨询有限公司"),
        "vendor_tax_id": (W("91110108MA01CW7K2B", 0.64), "91110108MA01CW7K2D"),
        "invoice_number":(C("HX-2026-005519", 0.98), "HX-2026-005519"),
        "invoice_date":  (C("2026-05-20", 0.97), "2026-05-20"),
        "due_date":      (W("2026-06-09", 0.61), "2026-06-19"),
        "po_number":     (C("CN-PO-31188", 0.94), "CN-PO-31188"),
        "currency":      (C("CNY", 0.99), "CNY"),
        "subtotal":      (C("120000.00", 0.97), "120000.00"),
        "tax":           (C("7200.00", 0.96), "7200.00"),
        "total_amount":  (C("127200.00", 0.98), "127200.00"),
        "bank_account":  (C("ABC-6228-4801-9930-722", 0.95), "ABC-6228-4801-9930-722"),
    }, "line_items": [{"description": "管理咨询服务费", "qty": 1, "unit_price": 120000.0, "amount": 120000.0}]},

    # 14 — GBP; wrong tax_id, wrong invoice_number, wrong subtotal (bad)
    {"key": "INV-014", "fields": {
        "vendor_name":   (C("Camden Textiles Ltd", 0.98), "Camden Textiles Ltd"),
        "vendor_tax_id": (W("GB-771-2208-44", 0.63), "GB-771-2280-44"),
        "invoice_number":(W("CT-2026-1118", 0.70), "CT-2026-1188"),
        "invoice_date":  (C("2026-03-30", 0.96), "2026-03-30"),
        "due_date":      (C("2026-04-29", 0.95), "2026-04-29"),
        "po_number":     (C("PO-UK-5521", 0.94), "PO-UK-5521"),
        "currency":      (C("GBP", 0.98), "GBP"),
        "subtotal":      (W("8100.00", 0.49, shape="bad"), "8400.00"),
        "tax":           (C("1680.00", 0.95), "1680.00"),
        "total_amount":  (C("10080.00", 0.94), "10080.00"),
        "bank_account":  (C("GB94-BARC-2003-1842-7733-01", 0.96), "GB94-BARC-2003-1842-7733-01"),
    }, "line_items": [{"description": "Cotton roll 50m", "qty": 120, "unit_price": 70.0, "amount": 8400.0}]},

    # 15 — USD; wrong po, correct-but-unsure invoice_date (mid), all else correct
    {"key": "INV-015", "fields": {
        "vendor_name":   (C("Aurora Analytics Inc", 0.98), "Aurora Analytics Inc"),
        "vendor_tax_id": (C("US-27-7741200", 0.96), "US-27-7741200"),
        "invoice_number":(C("AAI-2026-33120", 0.98), "AAI-2026-33120"),
        "invoice_date":  (C("2026-01-15", 0.52), "2026-01-15"),  # correct, unsure -> 0.70-0.90
        "due_date":      (C("2026-02-14", 0.96), "2026-02-14"),
        "po_number":     (W("PO-12140", 0.58), "PO-11240"),
        "currency":      (C("USD", 0.99), "USD"),
        "subtotal":      (C("5000.00", 0.97), "5000.00"),
        "tax":           (C("0.00", 0.95), "0.00"),
        "total_amount":  (C("5000.00", 0.98), "5000.00"),
        "bank_account":  (C("US33-CITI-7720-1148", 0.96), "US33-CITI-7720-1148"),
    }, "line_items": [{"description": "Analytics subscription (yr)", "qty": 1, "unit_price": 5000.0, "amount": 5000.0}]},

    # 16 — Indonesian; wrong invoice_date (year), wrong total (bad), wrong bank
    {"key": "INV-016", "fields": {
        "vendor_name":   (C("PT Cipta Karya Mandiri", 0.98), "PT Cipta Karya Mandiri"),
        "vendor_tax_id": (C("03.220.118.9-077.000", 0.96), "03.220.118.9-077.000"),
        "invoice_number":(C("CKM-2026-0488", 0.97), "CKM-2026-0488"),
        "invoice_date":  (W("2025-04-18", 0.64), "2026-04-18"),
        "due_date":      (C("2026-05-18", 0.95), "2026-05-18"),
        "po_number":     (C("PO-IDN-6602", 0.94), "PO-IDN-6602"),
        "currency":      (C("IDR", 0.98), "IDR"),
        "subtotal":      (C("33000000.00", 0.96), "33000000.00"),
        "tax":           (C("3630000.00", 0.95), "3630000.00"),
        "total_amount":  (W("36360000.00", 0.60, shape="bad"), "36630000.00"),
        "bank_account":  (W("BCA-3201-8980-1144", 0.66), "BCA-3201-8890-1144"),
    }, "line_items": [{"description": "Pekerjaan renovasi kantor", "qty": 1, "unit_price": 33000000.0, "amount": 33000000.0}]},

    # 17 — EUR; wrong tax, wrong bank, all else correct
    {"key": "INV-017", "fields": {
        "vendor_name":   (C("Lusitania Foods Lda", 0.98), "Lusitania Foods Lda"),
        "vendor_tax_id": (C("PT-509-882-117", 0.96), "PT-509-882-117"),
        "invoice_number":(C("LF-2026-7720", 0.98), "LF-2026-7720"),
        "invoice_date":  (C("2026-05-08", 0.97), "2026-05-08"),
        "due_date":      (C("2026-06-07", 0.96), "2026-06-07"),
        "po_number":     (C("PO-PT-4419", 0.95), "PO-PT-4419"),
        "currency":      (C("EUR", 0.99), "EUR"),
        "subtotal":      (C("7600.00", 0.97), "7600.00"),
        "tax":           (W("889.00", 0.57, shape="bad"), "988.00"),
        "total_amount":  (C("8588.00", 0.98), "8588.00"),
        "bank_account":  (W("PT50-0002-0123-1234-5678-9051-4", 0.67), "PT50-0002-0123-1234-5678-9015-4"),
    }, "line_items": [{"description": "Olive oil 5L tin", "qty": 200, "unit_price": 38.0, "amount": 7600.0}]},

    # 18 — USD; wrong currency, wrong tax, wrong total (extra digit, bad)
    {"key": "INV-018", "fields": {
        "vendor_name":   (C("Granite Peak Hardware Co", 0.98), "Granite Peak Hardware Co"),
        "vendor_tax_id": (C("US-62-1190334", 0.96), "US-62-1190334"),
        "invoice_number":(C("GPH-2026-50012", 0.97), "GPH-2026-50012"),
        "invoice_date":  (C("2026-02-26", 0.96), "2026-02-26"),
        "due_date":      (C("2026-03-28", 0.95), "2026-03-28"),
        "po_number":     (C("PO-29980", 0.94), "PO-29980"),
        "currency":      (W("USE", 0.55), "USD"),
        "subtotal":      (C("4500.00", 0.96), "4500.00"),
        "tax":           (W("351.00", 0.62), "315.00"),
        "total_amount":  (W("48150.00", 0.47, shape="bad"), "4815.00"),
        "bank_account":  (C("US18-USBK-5520-7741", 0.95), "US18-USBK-5520-7741"),
    }, "line_items": [{"description": "Cordless drill kit", "qty": 30, "unit_price": 150.0, "amount": 4500.0}]},

    # 19 — Chinese; wrong tax_id, wrong po, all else correct
    {"key": "INV-019", "fields": {
        "vendor_name":   (C("广州市远景制造有限公司", 0.98), "广州市远景制造有限公司"),
        "vendor_tax_id": (W("91440101MA9UF3210K", 0.64), "91440101MA9UF3201K"),
        "invoice_number":(C("YJ-2026-440021", 0.98), "YJ-2026-440021"),
        "invoice_date":  (C("2026-06-10", 0.97), "2026-06-10"),
        "due_date":      (W("2026-07-01", 0.62), "2026-07-10"),
        "po_number":     (W("CN-PO-77540", 0.59), "CN-PO-77450"),
        "currency":      (C("CNY", 0.99), "CNY"),
        "subtotal":      (C("180000.00", 0.97), "180000.00"),
        "tax":           (C("23400.00", 0.96), "23400.00"),
        "total_amount":  (C("203400.00", 0.98), "203400.00"),
        "bank_account":  (C("BOC-6217-8800-2143-9001", 0.95), "BOC-6217-8800-2143-9001"),
    }, "line_items": [{"description": "注塑模具加工", "qty": 6, "unit_price": 30000.0, "amount": 180000.0}]},

    # 20 — GBP; confident-mistake invoice_number, wrong due_date, wrong bank
    {"key": "INV-020", "fields": {
        "vendor_name":   (C("Thames Valley Catering Ltd", 0.98), "Thames Valley Catering Ltd"),
        "vendor_tax_id": (C("GB-204-5519-83", 0.96), "GB-204-5519-83"),
        "invoice_number":(W("TVC-2026-2240", 0.90), "TVC-2026-2204"),  # confident mistake -> 0.90-0.95
        "invoice_date":  (C("2026-04-12", 0.96), "2026-04-12"),
        "due_date":      (W("2026-05-21", 0.67), "2026-05-12"),
        "po_number":     (C("PO-UK-3380", 0.94), "PO-UK-3380"),
        "currency":      (C("GBP", 0.98), "GBP"),
        "subtotal":      (C("2200.00", 0.96), "2200.00"),
        "tax":           (C("440.00", 0.95), "440.00"),
        "total_amount":  (C("2640.00", 0.94), "2640.00"),
        "bank_account":  (W("GB61-NWBK-6061-1331-9268-19", 0.66), "GB61-NWBK-6016-1331-9268-19"),
    }, "line_items": [{"description": "Corporate lunch buffet (head)", "qty": 110, "unit_price": 20.0, "amount": 2200.0}]},

    # 21 — USD; wrong tax_id, correct-but-unsure due_date (mid), all else correct
    {"key": "INV-021", "fields": {
        "vendor_name":   (C("Redwood Legal Partners LLP", 0.98), "Redwood Legal Partners LLP"),
        "vendor_tax_id": (W("US-83-4402915", 0.65), "US-83-4420915"),
        "invoice_number":(C("RLP-2026-00890", 0.98), "RLP-2026-00890"),
        "invoice_date":  (C("2026-05-25", 0.97), "2026-05-25"),
        "due_date":      (C("2026-06-24", 0.55), "2026-06-24"),  # correct, unsure -> 0.70-0.90
        "po_number":     (C("PO-66120", 0.95), "PO-66120"),
        "currency":      (C("USD", 0.99), "USD"),
        "subtotal":      (C("18000.00", 0.97), "18000.00"),
        "tax":           (C("0.00", 0.95), "0.00"),
        "total_amount":  (C("18000.00", 0.98), "18000.00"),
        "bank_account":  (C("US90-PNCB-3320-9981", 0.96), "US90-PNCB-3320-9981"),
    }, "line_items": [{"description": "Legal advisory (40h)", "qty": 40, "unit_price": 450.0, "amount": 18000.0}]},

    # 22 — Indonesian; wrong po, wrong subtotal, wrong total (bad)
    {"key": "INV-022", "fields": {
        "vendor_name":   (C("PT Bahari Logistik Indonesia", 0.98), "PT Bahari Logistik Indonesia"),
        "vendor_tax_id": (C("05.117.880.2-055.000", 0.96), "05.117.880.2-055.000"),
        "invoice_number":(C("BLI-2026-1190", 0.97), "BLI-2026-1190"),
        "invoice_date":  (C("2026-03-08", 0.96), "2026-03-08"),
        "due_date":      (C("2026-04-07", 0.95), "2026-04-07"),
        "po_number":     (W("PO-IDN-9912", 0.60), "PO-IDN-9921"),
        "currency":      (C("IDR", 0.98), "IDR"),
        "subtotal":      (W("20000000.00", 0.58), "22000000.00"),
        "tax":           (C("2420000.00", 0.95), "2420000.00"),
        "total_amount":  (W("24240000.00", 0.52, shape="bad"), "24420000.00"),
        "bank_account":  (C("Mandiri-1500-2284-7790", 0.95), "Mandiri-1500-2284-7790"),
    }, "line_items": [{"description": "Pengiriman kontainer 40ft", "qty": 4, "unit_price": 5500000.0, "amount": 22000000.0}]},

    # 23 — EUR; wrong invoice_number, wrong tax, all else correct
    {"key": "INV-023", "fields": {
        "vendor_name":   (C("Adriatic Marine Supplies Srl", 0.98), "Adriatic Marine Supplies Srl"),
        "vendor_tax_id": (C("IT-04428810231", 0.96), "IT-04428810231"),
        "invoice_number":(W("AMS-2026-6621", 0.65), "AMS-2026-6612"),
        "invoice_date":  (C("2026-02-14", 0.97), "2026-02-14"),
        "due_date":      (W("2026-03-06", 0.62), "2026-03-16"),
        "po_number":     (C("PO-IT-2218", 0.95), "PO-IT-2218"),
        "currency":      (C("EUR", 0.99), "EUR"),
        "subtotal":      (C("9400.00", 0.97), "9400.00"),
        "tax":           (W("2086.00", 0.57, shape="bad"), "2068.00"),
        "total_amount":  (C("11468.00", 0.98), "11468.00"),
        "bank_account":  (C("IT60-X054-2811-1010-0000-0123-456", 0.96), "IT60-X054-2811-1010-0000-0123-456"),
    }, "line_items": [{"description": "Marine rope 24mm (m)", "qty": 470, "unit_price": 20.0, "amount": 9400.0}]},

    # 24 — USD; wrong tax_id, wrong invoice_number (year), wrong tax (bad)
    {"key": "INV-024", "fields": {
        "vendor_name":   (C("Silverline Medical Devices Inc", 0.98), "Silverline Medical Devices Inc"),
        "vendor_tax_id": (W("US-44-9028217", 0.64), "US-44-9082217"),
        "invoice_number":(W("SMD-2020-0142", 0.70), "SMD-2026-0142"),
        "invoice_date":  (C("2026-06-02", 0.96), "2026-06-02"),
        "due_date":      (C("2026-07-02", 0.95), "2026-07-02"),
        "po_number":     (W("PO-77130", 0.60), "PO-77310"),
        "currency":      (C("USD", 0.98), "USD"),
        "subtotal":      (C("26000.00", 0.96), "26000.00"),
        "tax":           (W("182.00", 0.51, shape="bad"), "1820.00"),  # dropped a zero -> breaks arithmetic
        "total_amount":  (C("27820.00", 0.94), "27820.00"),
        "bank_account":  (C("US12-TDBK-4410-2298", 0.95), "US12-TDBK-4410-2298"),
    }, "line_items": [{"description": "Infusion pump unit", "qty": 20, "unit_price": 1300.0, "amount": 26000.0}]},

    # 25 — Chinese, all correct (clean baseline, anchors high bucket)
    {"key": "INV-025", "fields": {
        "vendor_name":   (C("成都蓝海软件有限公司", 0.98), "成都蓝海软件有限公司"),
        "vendor_tax_id": (C("91510100MA6C2L8X4P", 0.95), "91510100MA6C2L8X4P"),
        "invoice_number":(C("LH-2026-009921", 0.98), "LH-2026-009921"),
        "invoice_date":  (C("2026-05-18", 0.97), "2026-05-18"),
        "due_date":      (C("2026-06-17", 0.96), "2026-06-17"),
        "po_number":     (W("CN-PO-66210", 0.60), "CN-PO-66120"),
        "currency":      (C("CNY", 0.99), "CNY"),
        "subtotal":      (C("64000.00", 0.97), "64000.00"),
        "tax":           (W("384.00", 0.53, shape="bad"), "3840.00"),  # dropped a zero -> breaks arithmetic
        "total_amount":  (C("67840.00", 0.98), "67840.00"),
        "bank_account":  (C("CMB-6214-8300-1199-2240", 0.95), "CMB-6214-8300-1199-2240"),
    }, "line_items": [{"description": "企业管理软件年度授权", "qty": 1, "unit_price": 64000.0, "amount": 64000.0}]},
]


def build_fixture(spec: dict) -> dict:
    fields_out: dict[str, dict] = {}
    ground_truth: dict[str, str] = {}
    for key, (cell, gt) in spec["fields"].items():
        bbox = (BAD_BBOX if cell.get("shape") == "bad" else GOOD_BBOX)[key]
        fields_out[key] = {
            "value": cell["value"],
            "bbox_2d": list(bbox),
            "raw_text": cell["value"],
            "confidence": cell["confidence"],
        }
        ground_truth[key] = gt
    extraction = {
        "fields": fields_out,
        "line_items": [dict(li, bbox_2d=[80, 300 + 40 * i, 940, 335 + 40 * i])
                       for i, li in enumerate(spec.get("line_items", []))],
        "coord_space": "norm1000",
    }
    RawExtraction.model_validate(extraction)  # validate against the real contract
    return {"key": spec["key"], "extracted": extraction, "ground_truth": ground_truth}


def main() -> None:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    for old in DATASET_DIR.glob("*.json"):
        old.unlink()

    keys_seen: set[str] = set()
    n_fields = n_wrong = 0
    for spec in FIXTURES:
        for key, (cell, _) in spec["fields"].items():
            keys_seen.add(key)
            n_fields += 1
            n_wrong += int(cell["_status"] == "wrong")
        fixture = build_fixture(spec)
        (DATASET_DIR / f"{spec['key']}.json").write_text(
            json.dumps(fixture, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")

    missing = set(INVOICE_FIELDS) - keys_seen
    assert not missing, f"dataset missing invoice fields: {missing}"
    n_correct = n_fields - n_wrong
    print(f"wrote {len(FIXTURES)} fixtures to {DATASET_DIR}")
    print(f"fields total={n_fields} correct={n_correct} wrong={n_wrong} "
          f"({100 * n_correct / n_fields:.0f}% correct / {100 * n_wrong / n_fields:.0f}% wrong)")
    print(f"field keys covered: {sorted(keys_seen)}")


if __name__ == "__main__":
    main()
