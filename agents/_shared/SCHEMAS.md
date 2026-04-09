# SCHEMAS.md - Document Type JSON Schemas (All Agents)

> **Purpose:** Single source of truth for the three document type extraction schemas. Referenced by extraction, validation, and matching agents. Any schema change happens here, once.

---

## 1. Tally Sheet (入庫票)

```json
{
  "document_type": "tally_sheet",
  "date": "YYYY-MM-DD | null",
  "supplier_name": "string | null",
  "supplier_code": "string | null",
  "material_type": "HDPE | ABS | PP | PE | PVC | OTHER | null",
  "material_form": "カタマリ | ダンゴ | 粉砕 | ペレット | OTHER | null",
  "gross_weight_kg": "number | null",
  "tare_weight_kg": "number | null",
  "net_weight_kg": "number | null",
  "vehicle_number": "string | null",
  "notes": "string | null",
  "confidence_scores": {
    "date": "0.0-1.0",
    "supplier_name": "0.0-1.0",
    "supplier_code": "0.0-1.0",
    "material_type": "0.0-1.0",
    "material_form": "0.0-1.0",
    "gross_weight_kg": "0.0-1.0",
    "tare_weight_kg": "0.0-1.0",
    "net_weight_kg": "0.0-1.0",
    "vehicle_number": "0.0-1.0",
    "notes": "0.0-1.0"
  }
}
```

---

## 2. Invoice (請求書)

```json
{
  "document_type": "invoice",
  "invoice_number": "string | null",
  "invoice_date": "YYYY-MM-DD | null",
  "billing_period_start": "YYYY-MM-DD | null",
  "billing_period_end": "YYYY-MM-DD | null",
  "supplier_name": "string | null",
  "supplier_code": "string | null",
  "line_items": [
    {
      "material_type": "string | null",
      "material_form": "string | null",
      "quantity_kg": "number | null",
      "unit_price_jpy": "number | null",
      "amount_jpy": "number | null"
    }
  ],
  "subtotal_jpy": "number | null",
  "tax_rate": "0.08 | 0.10 | null",
  "tax_amount_jpy": "number | null",
  "total_jpy": "number | null",
  "confidence_scores": {
    "invoice_number": "0.0-1.0",
    "invoice_date": "0.0-1.0",
    "billing_period_start": "0.0-1.0",
    "billing_period_end": "0.0-1.0",
    "supplier_name": "0.0-1.0",
    "supplier_code": "0.0-1.0",
    "line_items": "0.0-1.0",
    "subtotal_jpy": "0.0-1.0",
    "tax_rate": "0.0-1.0",
    "tax_amount_jpy": "0.0-1.0",
    "total_jpy": "0.0-1.0"
  }
}
```

---

## 3. Delivery Slip (納品書)

```json
{
  "document_type": "delivery_slip",
  "delivery_slip_number": "string | null",
  "delivery_date": "YYYY-MM-DD | null",
  "supplier_name": "string | null",
  "supplier_code": "string | null",
  "material_type": "string | null",
  "material_form": "string | null",
  "delivered_weight_kg": "number | null",
  "vehicle_number": "string | null",
  "notes": "string | null",
  "confidence_scores": {
    "delivery_slip_number": "0.0-1.0",
    "delivery_date": "0.0-1.0",
    "supplier_name": "0.0-1.0",
    "supplier_code": "0.0-1.0",
    "material_type": "0.0-1.0",
    "material_form": "0.0-1.0",
    "delivered_weight_kg": "0.0-1.0",
    "vehicle_number": "0.0-1.0",
    "notes": "0.0-1.0"
  }
}
```

---

## 4. Schema Rules

- Every field except `document_type` is nullable
- Null fields MUST have confidence score 0.0
- `confidence_scores` object is REQUIRED and must cover every extraction field
- No additional keys beyond what is defined here
- Dates always YYYY-MM-DD
- Weights always in kilograms (kg)
- Prices always in Japanese yen (JPY)

---

## 5. Versioning

| Schema | Version | Last Updated |
|---|---|---|
| Tally Sheet | 1.0 | 2026-04-06 |
| Invoice | 1.0 | 2026-04-06 |
| Delivery Slip | 1.0 | 2026-04-06 |
