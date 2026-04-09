# SKILL.md - Validation Agent Capabilities

---

## 1. Skill Registry

| Skill ID | Name | Input | Output |
|---|---|---|---|
| `validate_tally` | Tally Sheet Validation | Extracted tally JSON | `ValidationResult` |
| `validate_invoice` | Invoice Validation | Extracted invoice JSON | `ValidationResult` |

> Delivery slips have no validation rules in v1 (no cross-field math to check).

---

## 2. Skill: Tally Sheet Validation (`validate_tally`)

### Rules Applied

| Rule ID | Check | Tolerance |
|---|---|---|
| TS-001 | `net_weight_kg == gross_weight_kg - tare_weight_kg` | ±0.5 kg |
| TS-002 | `gross > 0 AND tare >= 0 AND net > 0` | None |
| TS-003 | `gross_weight_kg > tare_weight_kg` | None |

---

## 3. Skill: Invoice Validation (`validate_invoice`)

### Rules Applied

| Rule ID | Check | Tolerance |
|---|---|---|
| INV-001 | `SUM(line_items.amount_jpy) == subtotal_jpy` | ±1 JPY |
| INV-002 | `line_item.amount_jpy == quantity_kg × unit_price_jpy` | ±1 JPY |
| INV-003 | `tax_amount_jpy == subtotal_jpy × tax_rate` | ±1 JPY |
| INV-004 | `total_jpy == subtotal_jpy + tax_amount_jpy` | ±1 JPY |

---

## 4. Output Contract

```json
{
  "passed": true/false,
  "errors": [
    {
      "rule_id": "string",
      "description": "string",
      "expected": "number",
      "actual": "number",
      "tolerance": "number",
      "unit": "string"
    }
  ]
}
```

---

## 5. Skill Versioning

| Skill | Version | Last Updated |
|---|---|---|
| `validate_tally` | 1.0 | 2026-04-06 |
| `validate_invoice` | 1.0 | 2026-04-06 |
