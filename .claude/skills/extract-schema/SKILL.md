---
name: extract-schema
description: Validate Japanese document extraction JSON against VERIDIAN schemas. Use when reviewing AI extraction output, building or modifying extraction pipelines, or debugging schema validation failures.
user-invocable: true
allowed-tools: Read Grep Glob
---

# Extract Schema Validator

You are validating AI-extracted JSON from Japanese trade documents against VERIDIAN's document schemas.

## Document Types and Required Fields

### 納品書 (Delivery Slip)
```json
{
  "document_type": "delivery_slip",
  "supplier_name": "string (Japanese)",
  "delivery_date": "YYYY-MM-DD",
  "destination": "string",
  "line_items": [
    {
      "material_type": "string (e.g., HDPE, ABS)",
      "material_form": "string (e.g., カタマリ, ダンゴ, 粉砕)",
      "quantity": "number",
      "unit": "string (kg/ton)",
      "weight_gross": "number",
      "weight_tare": "number",
      "weight_net": "number"
    }
  ],
  "total_weight": "number",
  "vehicle_number": "string (optional)",
  "notes": "string (optional)"
}
```

### 請求書 (Invoice)
```json
{
  "document_type": "invoice",
  "invoice_number": "string",
  "invoice_date": "YYYY-MM-DD",
  "supplier_name": "string (Japanese)",
  "billing_period": { "start": "YYYY-MM-DD", "end": "YYYY-MM-DD" },
  "line_items": [
    {
      "description": "string",
      "material_type": "string",
      "quantity": "number",
      "unit_price": "number",
      "amount": "number",
      "tax_rate": "number (0.10 for standard)",
      "weight_kg": "number"
    }
  ],
  "subtotal": "number",
  "tax_amount": "number",
  "total_amount": "number",
  "payment_due_date": "YYYY-MM-DD",
  "bank_details": "object (optional)"
}
```

### 入庫票 (Warehouse Tally Sheet)
```json
{
  "document_type": "tally_sheet",
  "tally_date": "YYYY-MM-DD",
  "warehouse_location": "string",
  "recorded_by": "string (optional)",
  "line_items": [
    {
      "material_type": "string",
      "material_form": "string",
      "lot_number": "string (optional)",
      "weight_measured": "number",
      "scale_id": "string (optional)",
      "measurement_time": "HH:MM (optional)"
    }
  ],
  "total_weight": "number",
  "notes": "string (optional, handwritten remarks)"
}
```

## Validation Rules

When reviewing extracted JSON:

1. **Schema Completeness** - All required fields must be present and non-null
2. **Math Integrity** - Sum of line_items weights/amounts must equal totals (tolerance: 0.5%)
3. **Type Correctness** - Dates as YYYY-MM-DD, numbers as numbers (not strings), weights in consistent units
4. **Japanese Text Handling** - Supplier names, material forms, and notes may contain kanji/katakana; these must be preserved exactly
5. **Net Weight Formula** - weight_net = weight_gross - weight_tare (validate this arithmetic)
6. **Tax Calculation** - tax_amount = subtotal * tax_rate (standard 10% consumption tax)
7. **Confidence Scores** - If extraction includes confidence scores, flag any field below 0.85

## Common Extraction Errors to Flag

- Material form misread (カタマリ vs ダンゴ vs 粉砕)
- Handwritten number ambiguity (1/7, 6/0, 3/8)
- Missing decimal points in weights
- Unit confusion (kg vs ton)
- Date format errors (Japanese era vs Western calendar)

## Output Format

For each validation, report:
- PASS/FAIL status per field
- Math integrity check results
- Flagged fields with reasons
- Suggested corrections where possible
