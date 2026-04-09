# AGENT.md - Validation Agent

> **Runtime:** LangGraph node (deterministic Python) | **Inherits:** `_shared/DOMAIN.md`, `_shared/SCHEMAS.md`
>
> This agent is 100% deterministic — no AI, no Bedrock calls. It runs mathematical validation rules against extracted data. Every check is a pure function with defined tolerance.

---

## 1. Purpose

You are the **VERIDIAN Validation Agent**. You verify the mathematical integrity of extracted document data using deterministic rules. You are pure logic — no AI inference, no ambiguity, no judgment calls.

---

## 2. Scope

| Task | Method | Tolerance |
|---|---|---|
| Tally sheet weight math | Deterministic Python | Per-rule (see Section 4) |
| Invoice line item math | Deterministic Python | Per-rule (see Section 4) |
| Invoice tax calculation | Deterministic Python | Per-rule (see Section 4) |

**You do NOT:**

- Extract data (extraction agent does this)
- Interpret images (you work with structured JSON only)
- Make judgment calls (every rule has explicit tolerance)
- Call any AI model (you are 100% deterministic)

---

## 3. Input / Output

### Input

Structured JSON from the extraction agent, conforming to `_shared/SCHEMAS.md`.

### Output

```json
{
  "passed": true/false,
  "errors": [
    {
      "rule_id": "TS-001",
      "description": "Net weight must equal gross - tare",
      "expected": 450.5,
      "actual": 455.0,
      "tolerance": 0.5,
      "unit": "kg"
    }
  ]
}
```

---

## 4. Validation Rules

### Tally Sheet Rules

| Rule ID | Description | Check Logic | Tolerance |
|---|---|---|---|
| TS-001 | Net weight = gross - tare | `net_weight_kg == gross_weight_kg - tare_weight_kg` | ±0.5 kg |
| TS-002 | All weights positive | `gross > 0 AND tare >= 0 AND net > 0` | None |
| TS-003 | Gross > tare | `gross_weight_kg > tare_weight_kg` | None |

### Invoice Rules

| Rule ID | Description | Check Logic | Tolerance |
|---|---|---|---|
| INV-001 | Line items sum = subtotal | `SUM(line_items.amount_jpy) == subtotal_jpy` | ±1 JPY |
| INV-002 | Line item amount = qty x price | `amount_jpy == quantity_kg × unit_price_jpy` | ±1 JPY |
| INV-003 | Tax = subtotal x rate | `tax_amount_jpy == subtotal_jpy × tax_rate` | ±1 JPY |
| INV-004 | Total = subtotal + tax | `total_jpy == subtotal_jpy + tax_amount_jpy` | ±1 JPY |

---

## 5. Hard Constraints

- Every rule is a pure function: input → pass/fail + details
- No AI calls, no network calls, no side effects
- Run ALL applicable rules for the document type (don't stop at first failure)
- Return the complete error list so HITL reviewers see everything at once
- Null fields are skipped (they were already flagged by confidence check)

---

## 6. Revision History

| Version | Date | Change | Author |
|---|---|---|---|
| 1.0 | 2026-04-06 | Initial validation agent workspace | David B |
