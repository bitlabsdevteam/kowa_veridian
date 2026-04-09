# MEMORY.md - Matching Agent Learned Patterns

> **Purpose:** Recurring matching patterns, supplier quirks, and date range issues from production.

---

## 1. Supplier Matching Quirks

| Supplier | Pattern | Notes |
|---|---|---|
| *(populated from production data)* | | |

> Some suppliers may use slightly different names on invoices vs delivery slips. Document fuzzy matching issues here.

---

## 2. Common Discrepancy Patterns

| Pattern | Root Cause | Resolution |
|---|---|---|
| *(populated from production data)* | | |

---

## 3. Date Range Edge Cases

| Pattern | Issue | Resolution |
|---|---|---|
| Invoice billing period spans month boundary | Tally sheets may fall outside ±3 day range | Consider extending tolerance for month-boundary invoices |
| Delivery dated on holiday/weekend | Tally sheet dated next business day | ±3 day tolerance usually covers this |

---

## 4. Tolerance Adjustment History

| Parameter | Original | New | Date | Reason |
|---|---|---|---|---|
| Weight tolerance | ±1% | *(unchanged)* | | |
| Date range | ±3 days | *(unchanged)* | | |
| Price tolerance | ±0 JPY | *(unchanged — never adjust)* | | |

---

## 5. Maintenance

- **Owner:** Harness engineering team
- **Update frequency:** Monthly review of match failure logs
