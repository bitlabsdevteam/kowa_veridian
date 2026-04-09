---
name: jp-docs
description: Reference for Japanese document types and trade terminology used in Kowa Tsusho supply chain. Use when working with document schemas, extraction logic, UI labels, or any Japanese trade terms.
user-invocable: true
disable-model-invocation: false
allowed-tools: Read Grep Glob
---

# Japanese Document & Trade Term Reference

Reference guide for Japanese document types, trade terminology, and domain-specific vocabulary used in Kowa Tsusho's plastic materials trading business.

## Document Types

### 納品書 (のうひんしょ / Nouhin-sho) — Delivery Slip
- **Purpose:** Accompanies goods during delivery; declares what is being shipped
- **Issued by:** Supplier
- **Contains:** Supplier name, delivery date, material list, declared weights, vehicle info
- **Format:** Typically printed, sometimes handwritten additions
- **Key fields:** 品名 (product name), 数量 (quantity), 重量 (weight), 納品日 (delivery date)

### 請求書 (せいきゅうしょ / Seikyuu-sho) — Invoice
- **Purpose:** Billing document requesting payment for delivered goods
- **Issued by:** Supplier
- **Contains:** Invoice number, billing period, line items with prices, tax, payment terms
- **Format:** Printed, received via email or mail
- **Key fields:** 請求金額 (billed amount), 税額 (tax amount), 支払期日 (payment due date), 単価 (unit price)

### 入庫票 (にゅうこひょう / Nyuuko-hyou) — Warehouse Tally Sheet
- **Purpose:** Records actual measured weights when goods arrive at warehouse
- **Issued by:** Warehouse staff (Kowa employees)
- **Contains:** Date, material type, measured weights, scale readings
- **Format:** Handwritten on paper forms (primary challenge for AI extraction)
- **Key fields:** 計量日 (measurement date), 実測重量 (measured weight), 計量器 (scale ID)

## Material Types

### Plastic Resins
| Japanese | Reading | English | Common Use |
|----------|---------|---------|------------|
| HDPE | エイチディーピーイー | High-Density Polyethylene | Containers, pipes |
| ABS | エービーエス | Acrylonitrile Butadiene Styrene | Electronics housings |
| PP | ピーピー | Polypropylene | Packaging, automotive |
| PET | ペット | Polyethylene Terephthalate | Bottles |
| PS | ピーエス | Polystyrene | Packaging foam |
| PVC | ピーブイシー | Polyvinyl Chloride | Pipes, cables |

### Material Forms (Trade Jargon)
| Japanese | Reading | Meaning | Description |
|----------|---------|---------|-------------|
| カタマリ | katamari | Lump/Chunk | Large solid pieces of plastic material |
| ダンゴ | dango | Ball/Pellet | Rounded/compacted form of plastic material |
| 粉砕 | funsai | Crushed/Ground | Mechanically ground/shredded plastic material |
| ペレット | peretto | Pellet | Standard manufactured pellet form |
| フレーク | fureeku | Flake | Thin flat pieces from shredding process |
| バージン | baajin | Virgin | New/unused material (not recycled) |
| リサイクル | risaikuru | Recycled | Reprocessed material |

## Weight & Measurement Terms

| Japanese | Reading | English | Notes |
|----------|---------|---------|-------|
| 総重量 | sou-juuryou | Gross weight | Total including container/vehicle |
| 風袋 | fuutai | Tare weight | Weight of container/packaging |
| 正味重量 | shoumi-juuryou | Net weight | Gross minus tare |
| キログラム / kg | kiroguramu | Kilogram | Standard unit |
| トン / t | ton | Metric ton | 1,000 kg |
| 歩留まり | budomari | Yield rate | % of usable material after processing |

## Business & Workflow Terms

| Japanese | Reading | English | Context |
|----------|---------|---------|---------|
| 国内取引進行表 | kokunai torihiki shinkou-hyou | Domestic trade progress ledger | The Excel master ledger being replaced by VERIDIAN |
| 仕入先 | shiire-saki | Supplier/Vendor | Company selling materials to Kowa |
| 得意先 | tokuisaki | Customer/Client | Company buying from Kowa |
| 検収 | kenshuu | Acceptance inspection | Formal receipt confirmation of goods |
| 照合 | shougou | Matching/Reconciliation | The 3-way matching process |
| 差異 | sai | Discrepancy/Difference | Weight or amount mismatch |
| 承認 | shounin | Approval | Human approval in HITL workflow |
| 却下 | kyakka | Rejection | Human rejection in HITL workflow |
| 保留 | horyuu | On hold/Pending | Awaiting further information |

## Date Formats

Japanese documents may use multiple date formats:

| Format | Example | Notes |
|--------|---------|-------|
| Western | 2026-04-05 | ISO standard, used in system |
| Japanese era | 令和8年4月5日 | Reiwa 8 = 2026 |
| Short Japanese | R8.4.5 | Abbreviated era format |
| Slash format | 2026/04/05 | Common in printed documents |

**Conversion:** Reiwa year + 2018 = Western year (e.g., 令和8年 = 2026)

## Number Formats

| Type | Example | Notes |
|------|---------|-------|
| Half-width | 12345 | Standard in systems |
| Full-width | １２３４５ | Common in handwritten/older printed docs |
| With comma | 12,345 | Common in printed invoices |
| With 円 | 12,345円 | Japanese yen notation |

**Important:** Always normalize to half-width numbers in extraction output.

## Common Handwriting Challenges

Characters frequently confused in handwritten tally sheets:
- 1 (いち) vs 7 (なな) — serif vs no serif
- 6 (ろく) vs 0 (ゼロ) — open vs closed loop
- 3 (さん) vs 8 (はち) — similar curves
- カ vs 力 (katakana ka vs kanji chikara)
- ロ vs 口 (katakana ro vs kanji kuchi)

## Tax Rules

- Standard consumption tax rate: **10%** (標準税率)
- Reduced rate (food/beverages): **8%** (軽減税率) — not applicable to plastic materials
- Invoice system (インボイス制度): Qualified invoice format required since October 2023
