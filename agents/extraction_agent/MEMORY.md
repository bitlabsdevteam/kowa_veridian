# MEMORY.md - Extraction Agent Learned Patterns

> **Purpose:** Edge cases, handwriting patterns, and HITL correction patterns that improve extraction quality. Maintained by the harness team from production data.

---

## 1. Known Document Patterns

### 1.1 Tally Sheet (入庫票) Patterns

- **Layout:** Single-page form with printed field labels and handwritten values
- **Common field locations:** Date at top-right, supplier at top-left, weights in center table
- **Vehicle number:** Often in margin or dedicated box at bottom
- **Multiple entries:** Some tally sheets have multiple material rows on one page
- **Stamp marks:** Red ink stamps (判子) may overlap text — ignore stamps, extract text underneath

### 1.2 Invoice (請求書) Patterns

- **Layout:** Multi-page possible; line items in table, totals at bottom
- **Billing period:** Usually at top as "○月○日〜○月○日"
- **Tax line:** May appear as "消費税 (10%)" or "税込" or separate line
- **Supplier letterhead:** Company name, address, registration number at top

### 1.3 Delivery Slip (納品書) Patterns

- **Layout:** Single-page, accompanies physical delivery
- **Carbon copies:** Often on NCR paper — colors may be faded
- **Handwritten additions:** Drivers sometimes annotate printed forms

---

## 2. Known Edge Cases

### 2.1 Weight Edge Cases

| Edge Case | Correct Handling |
|---|---|
| Comma separator (1,250 kg) | Parse as 1250.0 kg |
| Period separator (1.250 kg) | Context: if > 100 likely thousands (1250 kg); if < 100 likely decimal (1.25 kg) |
| Weight column blank | Null, confidence 0.0 |
| Crossed out and rewritten | Use rewritten value, confidence 0.6-0.7 |
| "約" (approximately) prefix | Extract number, confidence 0.7, note "approximate" |

### 2.2 Date Edge Cases

| Edge Case | Correct Handling |
|---|---|
| Japanese era (令和8年) | Convert per era table in `_shared/DOMAIN.md` |
| Abbreviated era (R8) | R=令和, H=平成, S=昭和 |
| Month/day only (no year) | Null, confidence 0.0 — never assume current year |
| Stamped date | Extract normally, confidence 0.9+ if legible |

### 2.3 Supplier Name Edge Cases

| Edge Case | Correct Handling |
|---|---|
| "(株)" abbreviation | Extract as-is; harness handles fuzzy matching |
| Partially illegible | Extract legible portion, confidence 0.5-0.7 |
| Multiple names | Extract the one in the designated field |

---

## 3. Correction Patterns (Updated by Harness Team)

| Date Added | Pattern | Incorrect | Correct | Frequency |
|---|---|---|---|---|
| *(populated from production data)* | | | | |

> **Process:** Review HITL corrections weekly. If a pattern appears 3+ times, add it here.

---

## 4. Maintenance

- **Owner:** Harness engineering team
- **Update frequency:** Weekly from HITL correction logs
- **Token budget:** This file is loaded on every invocation — keep it concise
