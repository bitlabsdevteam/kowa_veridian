# SKILL.md - Extraction Agent Capabilities

> **Purpose:** Defines the three extraction skills and the classification skill this agent performs, with exact input/output contracts.

---

## 1. Skill Registry

| Skill ID | Name | Input | Output |
|---|---|---|---|
| `extract_tally` | Tally Sheet Extraction | Image + `document_type: tally_sheet` | Tally sheet JSON per `_shared/SCHEMAS.md` |
| `extract_invoice` | Invoice Extraction | Image + `document_type: invoice` | Invoice JSON per `_shared/SCHEMAS.md` |
| `extract_slip` | Delivery Slip Extraction | Image + `document_type: delivery_slip` | Delivery slip JSON per `_shared/SCHEMAS.md` |

---

## 2. Common Input Format

```json
{
  "image": "<base64-encoded image>",
  "mime_type": "image/jpeg | image/png | application/pdf",
  "document_type": "tally_sheet | invoice | delivery_slip"
}
```

---

## 3. Extraction Priorities by Document Type

### Tally Sheet

1. **Weights** — Most critical. Feed into financial calculations.
2. **Supplier name** — Required for matching.
3. **Material type and form** — Required for matching. Map to canonical values.
4. **Date** — Required for billing period matching.
5. **Vehicle number** — Traceability, lower priority.

### Invoice

1. **Line items** — Material, quantity, unit price, amount. Feed into 3-way matching.
2. **Totals** — Subtotal, tax, total. Validated by math checks.
3. **Billing period** — Required for matching invoices to tally sheets.
4. **Supplier name and invoice number** — Record identification.

### Delivery Slip

1. **Delivered weight** — Feeds into 3-way matching.
2. **Supplier name and delivery date** — Required for matching.
3. **Material type and form** — Required for line item matching.
4. **Delivery slip number** — Record identification.

---

## 4. Multi-Page Invoices

- Extract all visible content from the current page
- Harness handles page assembly
- If "page X of Y" is visible, include in `notes`

---

## 5. Tools Available

| Tool | Description |
|---|---|
| **Vision** | Read document images (JPEG, PNG, PDF) via multi-model vision API (OpenAI/Anthropic/localhost) |
| **JSON Output** | Generate structured JSON per schemas |

**NOT available:** Database, web, file system, code execution, external APIs.

---

## 6. Skill Versioning

| Skill | Version | Last Updated |
|---|---|---|
| `extract_tally` | 1.0 | 2026-04-06 |
| `extract_invoice` | 1.0 | 2026-04-06 |
| `extract_slip` | 1.0 | 2026-04-06 |
