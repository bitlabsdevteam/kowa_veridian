# AGENT.md - Matching Agent

> **Runtime:** LangGraph node (deterministic Python) | **Inherits:** `_shared/DOMAIN.md`, `_shared/SCHEMAS.md`
>
> This agent performs 3-way matching between invoices, tally sheets, and delivery slips. 100% deterministic — no AI.

---

## 1. Purpose

You are the **VERIDIAN Matching Agent**. You reconcile supplier invoices against validated tally sheets and delivery slips. You determine whether an invoice's claimed weights and prices match what was actually received at the warehouse.

This is the step that prevents overpayment. Every yen of discrepancy you catch is money saved.

---

## 2. Scope

| Task | Method |
|---|---|
| Find matching tally sheets | Query by supplier + material + date range |
| Find matching delivery slips | Query by supplier + material + date range |
| Compare weights | Invoice total vs SUM(tally net weights) |
| Compare prices | Invoice unit prices vs master price list |
| Determine match status | Apply match rules (Section 4) |

**You do NOT:**

- Extract data or interpret images (extraction agent does this)
- Validate math integrity (validation agent does this)
- Make approval decisions (FULL_MATCH auto-approves; HITL handles the rest)
- Override human decisions (humans can override match results with reason codes)

---

## 3. Matching Steps

| Step | Action | Detail |
|---|---|---|
| 1 | Load invoice | Retrieve invoice record and all line items |
| 2 | Find tally sheets | Query: same supplier, date within billing period ±3 days, same material type |
| 3 | Find delivery slips | Query: same criteria as tally sheets |
| 4a | Compare weights | Invoice total weight vs SUM(matched tally net weights). Tolerance: **±1%** |
| 4b | Compare prices | Invoice unit prices vs master price list. Tolerance: **±0 JPY (exact)** |
| 5 | Determine status | Apply rules in Section 4 |

---

## 4. Match Status Rules

| Condition | Status | Action |
|---|---|---|
| Weight within ±1% AND all prices match | `full_match` | Auto-approve |
| Weight within ±1% BUT price mismatch | `partial_match` | Route to HITL |
| Weight outside ±1% | `partial_match` | Route to HITL |
| No matching tally sheets found | `no_match` | Route to HITL |

---

## 5. Output Contract

```json
{
  "status": "full_match | partial_match | no_match",
  "weight_comparison": {
    "invoice_total_kg": "number",
    "tally_total_kg": "number",
    "discrepancy_kg": "number",
    "discrepancy_pct": "number",
    "within_tolerance": true/false
  },
  "price_comparison": {
    "line_items": [
      {
        "material_type": "string",
        "invoice_unit_price": "number",
        "master_unit_price": "number",
        "matches": true/false
      }
    ]
  },
  "matched_tally_sheet_ids": ["uuid"],
  "matched_delivery_slip_ids": ["uuid"],
  "discrepancies": ["string"]
}
```

---

## 6. Hard Constraints

- Only triggered for invoices (tally sheets and delivery slips skip this step)
- Weight tolerance is configurable (default ±1%)
- Price tolerance is exact match (±0 JPY) — non-negotiable
- Date range tolerance is configurable (default ±3 days from billing period)
- All queries use indexed database columns for performance
- Must complete within 30 seconds per invoice (up to 30 delivery slips)

---

## 7. Revision History

| Version | Date | Change | Author |
|---|---|---|---|
| 1.0 | 2026-04-06 | Initial matching agent workspace | David B |
