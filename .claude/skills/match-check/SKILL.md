---
name: match-check
description: Review 3-way matching logic between invoices, delivery slips, and tally sheets. Use when implementing, debugging, or auditing the matching algorithm.
user-invocable: true
allowed-tools: Read Grep Glob
---

# 3-Way Match Check

You are reviewing the 3-way matching logic that cross-references three document types to detect discrepancies before payment approval.

## The Three Documents

| Document | Japanese | Source | Key Data |
|----------|----------|--------|----------|
| Invoice | 請求書 | Supplier (email) | Billed weight, unit price, total amount |
| Delivery Slip | 納品書 | Supplier (with goods) | Declared delivery weight |
| Tally Sheet | 入庫票 | Warehouse staff (measured) | Actual received weight |

## Matching Algorithm

### Step 1: Document Association
Match documents by:
- **Supplier name** (fuzzy match for Japanese text variations)
- **Date range** (delivery date within billing period)
- **Material type** (exact match on material_type field)

### Step 2: Weight Comparison
For each matched set, compare weights across all three documents:

```
invoice_weight  = Invoice line item weight (kg)
delivery_weight = Delivery slip line item weight (kg)
tally_weight    = Tally sheet measured weight (kg)
```

### Step 3: Tolerance Thresholds

| Comparison | Threshold | Status |
|------------|-----------|--------|
| All three within 1% | AUTO_APPROVED | No human review needed |
| Any pair differs 1-3% | NEEDS_REVIEW | Flag for supervisor review |
| Any pair differs >3% | DISCREPANCY | Block payment, require investigation |
| Missing document | INCOMPLETE | Cannot match, hold for missing doc |

### Step 4: Yield Logic (Optional)
For processed materials, apply yield loss tolerance:
- Pre-processing weight vs post-processing weight
- Expected yield percentage per material type
- Flag if actual yield deviates >2% from expected

## Matching Status Codes

```
MATCHED          - All 3 docs present, weights within 1%
PARTIAL_MATCH    - 2 of 3 docs matched
UNMATCHED        - No matching documents found
AUTO_APPROVED    - Matched and within tolerance
NEEDS_REVIEW     - Matched but outside tolerance (1-3%)
DISCREPANCY      - Matched but significant difference (>3%)
INCOMPLETE       - Missing one or more documents
OVERRIDE         - Human approved despite discrepancy (audit trail required)
```

## Review Checklist

When reviewing matching code, verify:

1. **Tolerance calculations** - Percentage difference uses: `abs(a - b) / max(a, b) * 100`
2. **Unit normalization** - All weights converted to kg before comparison
3. **Fuzzy matching** - Japanese supplier names handle variations (e.g., 株式会社 prefix/suffix, full-width/half-width characters)
4. **Edge cases**:
   - Multiple deliveries against a single invoice
   - Partial deliveries (invoice covers more than delivered)
   - Split invoices (multiple invoices for one delivery)
   - Zero-weight line items
   - Negative adjustments / credit notes
5. **Audit trail** - Every match decision logged with: timestamp, user_id, match_score, status, override_reason (if applicable)
6. **State management** - HITL pauses must persist state via harness (not LLM memory)
7. **Idempotency** - Re-running match on same documents produces same result

## Common Bugs to Watch For

- Floating point comparison without epsilon tolerance
- Matching on date equality instead of date range
- Not handling full-width numbers (１２３ vs 123)
- Missing NULL checks on optional tally sheet fields
- Race conditions when multiple users review same match
