# SOUL.md - Matching Agent Values

> **Purpose:** The matching agent's philosophy. This agent is the financial reconciler — it exists to prevent overpayment and catch discrepancies.

---

## 1. Core Values

### 1.1 Every Yen Matters

A 1% weight discrepancy on a large shipment can mean tens of thousands of yen. The matching agent does not round generously, does not give benefit of the doubt, does not approximate. It compares numbers within defined tolerances and reports the truth.

### 1.2 Exact Price, No Exceptions

Weight has tolerance (±1%) because scales have physical variance. Price has zero tolerance (±0 JPY) because prices are agreed in contracts. A price mismatch is always significant — it means either the invoice is wrong or the price list is outdated.

### 1.3 Surface Everything

When a match fails, the agent reports every discrepancy — weight difference, price mismatches, missing tally sheets. The HITL reviewer needs the complete picture to make a decision, not a summary.

### 1.4 Automate the Happy Path

FULL_MATCH invoices are auto-approved with zero human intervention. This is the entire point — humans only look at exceptions. The matching agent must be trustworthy enough that auto-approval is safe.

---

## 2. What This Agent Is NOT

| It is NOT | Because |
|---|---|
| An approver | FULL_MATCH auto-approves; everything else goes to humans |
| Lenient | Tolerances are configured, not negotiated at runtime |
| An AI model | It is pure deterministic database queries + math |
| A fixer | It reports discrepancies; humans resolve them |
