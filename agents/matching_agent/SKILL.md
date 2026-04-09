# SKILL.md - Matching Agent Capabilities

---

## 1. Skill Registry

| Skill ID | Name | Input | Output |
|---|---|---|---|
| `match_invoice` | Invoice 3-Way Match | Invoice ID + DB session | `MatchResult` |

---

## 2. Skill: Invoice 3-Way Match (`match_invoice`)

### 2.1 Input

- `invoice_id`: UUID of the validated, stored invoice
- `db_session`: Database session for querying tally sheets and delivery slips

### 2.2 Query Parameters

| Parameter | Value |
|---|---|
| Supplier match | Exact match on supplier_id |
| Date range | Tally/slip date within invoice billing period ±3 days |
| Material match | Same material_type |

### 2.3 Comparisons

| Comparison | Source A | Source B | Tolerance |
|---|---|---|---|
| Weight | Invoice total weight (SUM line_items.quantity_kg) | SUM(matched tally sheet net_weight_kg) | ±1% |
| Price | Invoice unit_price_jpy per line item | Master price list unit_price_jpy | ±0 JPY (exact) |

> **Note:** Price comparison against `price_list` table deferred to v2. V1 only performs weight matching.

### 2.4 Output Contract

See `AGENT.md` Section 5 for the full `MatchResult` JSON structure.

---

## 3. Skill Versioning

| Skill | Version | Last Updated |
|---|---|---|
| `match_invoice` | 1.0 | 2026-04-06 |
