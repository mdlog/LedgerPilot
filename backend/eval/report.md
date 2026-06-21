# LedgerPilot Confidence Engine — Evaluation Report

_Measured, not magic: every number below comes from running the real `app.services.confidence.derive()` over labeled synthetic invoices and comparing **extracted** values against **ground truth**._

- Documents: **25**
- Fields evaluated: **275**

## (a) Overall extraction accuracy

**74.9%** (206 / 275 fields where extracted == ground_truth)

## (b) Calibration table

Fields bucketed by derived confidence. Empirical accuracy should rise as confidence rises — that monotonicity is the proof the gating is meaningful.

| confidence bucket | fields | correct | empirical accuracy |
|---|---:|---:|---:|
| >=0.95 | 192 | 190 | 99.0% |
| 0.90-0.95 | 13 | 12 | 92.3% |
| 0.70-0.90 | 63 | 4 | 6.3% |
| <0.70 | 7 | 0 | 0.0% |

**Calibration check:** MONOTONIC (accuracy rises with confidence)

## (c) Gating precision / recall

- **Auto-accept precision:** 98.5% — of 201 fields auto-accepted (status AUTO), this fraction were actually correct.
- **Error recall (errors caught):** 95.7% — of 69 incorrect fields, 66 were routed to REVIEW/BLOCK.

Gating status distribution: AUTO=201, REVIEW=74

### Errors that leaked through as AUTO (3)

| doc | field | extracted | ground_truth | confidence |
|---|---|---|---|---:|
| INV-004 | due_date | 2026-06-29 | 2026-06-28 | 0.944 |
| INV-010 | bank_account | BNI-0455-7718-2200 | BNI-0455-7781-2200 | 0.964 |
| INV-020 | invoice_number | TVC-2026-2240 | TVC-2026-2204 | 0.960 |

## Per-field accuracy

| field key | fields | correct | accuracy |
|---|---:|---:|---:|
| bank_account | 25 | 15 | 60.0% |
| currency | 25 | 24 | 96.0% |
| due_date | 25 | 19 | 76.0% |
| invoice_date | 25 | 21 | 84.0% |
| invoice_number | 25 | 18 | 72.0% |
| po_number | 25 | 14 | 56.0% |
| subtotal | 25 | 18 | 72.0% |
| tax | 25 | 17 | 68.0% |
| total_amount | 25 | 20 | 80.0% |
| vendor_name | 25 | 24 | 96.0% |
| vendor_tax_id | 25 | 16 | 64.0% |

