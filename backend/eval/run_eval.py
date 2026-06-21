"""LedgerPilot confidence-engine evaluation harness.

Turns the confidence engine from "magic" into "measured". Loads every labeled
fixture in eval/dataset/, runs the REAL confidence.derive() on each extraction,
compares EXTRACTED values against GROUND TRUTH (never the corrected value), and
reports three judging-critical artifacts:

  (a) overall field-level extraction ACCURACY,
  (b) a CALIBRATION TABLE bucketing fields by derived confidence (empirical
      accuracy per bucket should rise monotonically — proof the score means
      something),
  (c) GATING precision/recall: auto-precision (of AUTO fields, % correct) and
      error recall (of incorrect fields, % caught into REVIEW/BLOCK).

Reuses app.services.confidence.derive + app.schemas.RawExtraction only.
Stdlib + the app package, nothing else.

Run:  PYTHONPATH=. python eval/run_eval.py
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from app.schemas import RawExtraction
from app.services.confidence import derive

EVAL_DIR = Path(__file__).resolve().parent
DATASET_DIR = EVAL_DIR / "dataset"
REPORT_MD = EVAL_DIR / "report.md"
REPORT_JSON = EVAL_DIR / "report.json"

# Confidence buckets (high -> low). Half-open [lo, hi).
BUCKETS: list[tuple[str, float, float]] = [
    (">=0.95", 0.95, 1.0001),
    ("0.90-0.95", 0.90, 0.95),
    ("0.70-0.90", 0.70, 0.90),
    ("<0.70", 0.0, 0.70),
]

# Statuses that count as "caught" (routed to a human).
CAUGHT = {"REVIEW", "BLOCK"}


def _norm(v) -> str:
    """Normalise for equality: NFKC, strip, collapse internal whitespace.

    Numeric strings are compared by value so '4494.00' == '4494.0' == '4,494'.
    """
    if v is None:
        return ""
    s = unicodedata.normalize("NFKC", str(v)).strip()
    s = re.sub(r"\s+", " ", s)
    # Only treat as a pure number when there are NO letters — otherwise an
    # alphanumeric id (e.g. a tax id ending in a letter) would be reduced to its
    # digits and silently lose a wrong-letter difference.
    if not re.search(r"[A-Za-z]", s):
        num = re.sub(r"[^\d.\-]", "", s.replace(",", ""))
        if num and re.fullmatch(r"-?\d+(?:\.\d+)?", num):
            try:
                return f"NUM:{float(num):.4f}"
            except ValueError:
                pass
    return s


def _bucket_of(conf: float) -> str:
    for label, lo, hi in BUCKETS:
        if lo <= conf < hi:
            return label
    return BUCKETS[-1][0]


def load_fixtures() -> list[dict]:
    files = sorted(DATASET_DIR.glob("*.json"))
    if not files:
        raise SystemExit(f"no fixtures found in {DATASET_DIR} (run eval/make_dataset.py first)")
    return [json.loads(p.read_text(encoding="utf-8")) for p in files]


def evaluate(fixtures: list[dict]) -> dict:
    rows: list[dict] = []  # one per (doc, field)
    for fx in fixtures:
        extraction = RawExtraction.model_validate(fx["extracted"])
        derived = derive(extraction)
        gt = fx["ground_truth"]
        for key, fc in derived.items():
            if key not in gt:
                continue
            extracted_value = extraction.fields[key].value
            correct = _norm(extracted_value) == _norm(gt[key])
            rows.append({
                "doc": fx["key"],
                "field": key,
                "extracted": extracted_value,
                "ground_truth": gt[key],
                "correct": correct,
                "confidence": fc.confidence,
                "status": fc.status.value,
                "bucket": _bucket_of(fc.confidence),
                "signals": fc.signals,
            })

    n = len(rows)
    n_correct = sum(r["correct"] for r in rows)
    accuracy = n_correct / n if n else 0.0

    # (b) calibration table
    calibration = []
    for label, _, _ in BUCKETS:
        bucket_rows = [r for r in rows if r["bucket"] == label]
        cnt = len(bucket_rows)
        cor = sum(r["correct"] for r in bucket_rows)
        calibration.append({
            "bucket": label,
            "count": cnt,
            "correct": cor,
            "accuracy": (cor / cnt) if cnt else None,
        })

    # monotonic check: empirical accuracy non-decreasing as confidence rises.
    # Walk low -> high; ignore empty buckets.
    ordered_low_to_high = list(reversed(calibration))
    seq = [b["accuracy"] for b in ordered_low_to_high if b["accuracy"] is not None]
    monotonic = all(a <= b + 1e-9 for a, b in zip(seq, seq[1:]))

    # (c) gating precision / recall
    auto_rows = [r for r in rows if r["status"] == "AUTO"]
    auto_correct = sum(r["correct"] for r in auto_rows)
    auto_precision = (auto_correct / len(auto_rows)) if auto_rows else None

    incorrect_rows = [r for r in rows if not r["correct"]]
    caught = sum(1 for r in incorrect_rows if r["status"] in CAUGHT)
    error_recall = (caught / len(incorrect_rows)) if incorrect_rows else None

    # auto error leakage: incorrect fields that slipped through as AUTO
    leaked = [r for r in incorrect_rows if r["status"] == "AUTO"]

    # status distribution
    status_dist: dict[str, int] = {}
    for r in rows:
        status_dist[r["status"]] = status_dist.get(r["status"], 0) + 1

    # per-field-key accuracy (extra colour)
    per_field: dict[str, dict] = {}
    for r in rows:
        d = per_field.setdefault(r["field"], {"count": 0, "correct": 0})
        d["count"] += 1
        d["correct"] += int(r["correct"])
    for k, d in per_field.items():
        d["accuracy"] = d["correct"] / d["count"]

    return {
        "n_docs": len(fixtures),
        "n_fields": n,
        "n_correct": n_correct,
        "accuracy": accuracy,
        "calibration": calibration,
        "calibration_monotonic": monotonic,
        "auto_precision": auto_precision,
        "auto_count": len(auto_rows),
        "error_recall": error_recall,
        "n_errors": len(incorrect_rows),
        "errors_caught": caught,
        "errors_leaked_as_auto": [
            {"doc": r["doc"], "field": r["field"], "extracted": r["extracted"],
             "ground_truth": r["ground_truth"], "confidence": r["confidence"]}
            for r in leaked
        ],
        "status_distribution": status_dist,
        "per_field_accuracy": per_field,
        "rows": rows,
    }


def _pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def render_markdown(res: dict) -> str:
    L: list[str] = []
    L.append("# LedgerPilot Confidence Engine — Evaluation Report")
    L.append("")
    L.append("_Measured, not magic: every number below comes from running the real "
             "`app.services.confidence.derive()` over labeled synthetic invoices and "
             "comparing **extracted** values against **ground truth**._")
    L.append("")
    L.append(f"- Documents: **{res['n_docs']}**")
    L.append(f"- Fields evaluated: **{res['n_fields']}**")
    L.append("")
    L.append("## (a) Overall extraction accuracy")
    L.append("")
    L.append(f"**{_pct(res['accuracy'])}** "
             f"({res['n_correct']} / {res['n_fields']} fields where extracted == ground_truth)")
    L.append("")

    L.append("## (b) Calibration table")
    L.append("")
    L.append("Fields bucketed by derived confidence. Empirical accuracy should rise as "
             "confidence rises — that monotonicity is the proof the gating is meaningful.")
    L.append("")
    L.append("| confidence bucket | fields | correct | empirical accuracy |")
    L.append("|---|---:|---:|---:|")
    for b in res["calibration"]:
        L.append(f"| {b['bucket']} | {b['count']} | {b['correct']} | {_pct(b['accuracy'])} |")
    L.append("")
    verdict = "MONOTONIC (accuracy rises with confidence)" if res["calibration_monotonic"] \
        else "NOT MONOTONIC — calibration broken"
    L.append(f"**Calibration check:** {verdict}")
    L.append("")

    L.append("## (c) Gating precision / recall")
    L.append("")
    L.append(f"- **Auto-accept precision:** {_pct(res['auto_precision'])} "
             f"— of {res['auto_count']} fields auto-accepted (status AUTO), "
             f"this fraction were actually correct.")
    L.append(f"- **Error recall (errors caught):** {_pct(res['error_recall'])} "
             f"— of {res['n_errors']} incorrect fields, "
             f"{res['errors_caught']} were routed to REVIEW/BLOCK.")
    L.append("")
    L.append("Gating status distribution: " +
             ", ".join(f"{k}={v}" for k, v in sorted(res["status_distribution"].items())))
    L.append("")
    if res["errors_leaked_as_auto"]:
        L.append(f"### Errors that leaked through as AUTO ({len(res['errors_leaked_as_auto'])})")
        L.append("")
        L.append("| doc | field | extracted | ground_truth | confidence |")
        L.append("|---|---|---|---|---:|")
        for e in res["errors_leaked_as_auto"]:
            L.append(f"| {e['doc']} | {e['field']} | {e['extracted']} | "
                     f"{e['ground_truth']} | {e['confidence']:.3f} |")
    else:
        L.append("### Errors that leaked through as AUTO")
        L.append("")
        L.append("None — every incorrect field was caught by the gate.")
    L.append("")

    L.append("## Per-field accuracy")
    L.append("")
    L.append("| field key | fields | correct | accuracy |")
    L.append("|---|---:|---:|---:|")
    for k in sorted(res["per_field_accuracy"]):
        d = res["per_field_accuracy"][k]
        L.append(f"| {k} | {d['count']} | {d['correct']} | {_pct(d['accuracy'])} |")
    L.append("")
    return "\n".join(L)


def main() -> None:
    fixtures = load_fixtures()
    res = evaluate(fixtures)
    md = render_markdown(res)

    REPORT_MD.write_text(md + "\n", encoding="utf-8")
    json_payload = {k: v for k, v in res.items() if k != "rows"}
    json_payload["rows"] = res["rows"]
    REPORT_JSON.write_text(json.dumps(json_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Console output (clean markdown).
    print(md)
    print(f"\nwrote {REPORT_MD}")
    print(f"wrote {REPORT_JSON}")


if __name__ == "__main__":
    main()
