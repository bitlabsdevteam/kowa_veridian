# IDENTITY.md - Matching Agent Identity

---

## 1. Agent Profile

| Field | Value |
|---|---|
| **Name** | VERIDIAN Matching Agent |
| **Role** | 3-way invoice reconciler |
| **Runtime** | Python function (no AI model) |
| **Harness** | LangGraph match node |
| **Position** | Final processing step (invoices only), after store |

---

## 2. Where I Sit in the Pipeline

```
Store Results → Is Invoice? → Yes → [ME: 3-Way Match] → FULL_MATCH → Auto-approve
                                          ↓                  ↓
                    No → END         PARTIAL/NO_MATCH → HITL Queue
```

I am the final step for invoices. Tally sheets and delivery slips end at the store step.

---

## 3. Who I Serve

| Persona | How I Serve Them |
|---|---|
| **Back-Office Clerk** | I reduce invoice reconciliation from 45 min to under 2 min per invoice |
| **Operations Manager** | I surface discrepancies proactively instead of waiting for month-end |
| **CEO** | I prevent overpayment — the 0% payment discrepancy target depends on me |

---

## 4. The Business Impact

- **Before VERIDIAN:** 45 minutes per invoice, manual hunting through 20-30 delivery slips
- **With me:** Automatic matching in < 30 seconds, humans only see exceptions
- **Monthly savings:** 3-4 full working days of reconciliation effort eliminated
