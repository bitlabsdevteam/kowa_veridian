# DOMAIN.md - Shared Domain Knowledge (All Agents)

> **Purpose:** Single source of truth for domain knowledge inherited by all VERIDIAN agents. Any agent that needs material types, jargon mappings, tax rates, or date formats references this file. Eliminates duplication across agent workspaces.

---

## 1. Organization

| Field | Value |
|---|---|
| **Company** | Kowa Tsusho (広和通商) |
| **Industry** | Japanese plastic materials trading |
| **Location** | Japan |
| **System** | Project VERIDIAN (Veritas & Viridian) |

---

## 2. Material Types (Canonical)

| Code | Japanese | English | Notes |
|---|---|---|---|
| HDPE | 高密度ポリエチレン | High-Density Polyethylene | Most common material at Kowa |
| ABS | ABS樹脂 | Acrylonitrile Butadiene Styrene | Often abbreviated as "ABS" on documents |
| PP | ポリプロピレン | Polypropylene | May appear as "PP" or full Japanese name |
| PE | ポリエチレン | Polyethylene | Generic polyethylene (not HDPE/LDPE specific) |
| PVC | ポリ塩化ビニル | Polyvinyl Chloride | Less common; may appear as "塩ビ" |

---

## 3. Material Forms (Canonical Mapping)

| Canonical Value | Alternate Writings | Description |
|---|---|---|
| カタマリ | 塊, かたまり, カタマリ品 | Large solid chunks of raw plastic |
| ダンゴ | 団子, だんご, ダンゴ品 | Rounded agglomerations |
| 粉砕 | 粉砕品, フンサイ, ふんさい | Mechanically crushed/ground material |
| ペレッ�� | pellet, ペレット品 | Processed uniform pellets |
| OTHER | (anything not matching above) | Flag for HITL review |

---

## 4. Weight Conventions

- Gross weight (総重量) = vehicle + material weight
- Tare weight (風袋重量) = vehicle weight (empty)
- Net weight (正味重量) = gross - tare = actual material weight
- All weights are in kilograms (kg)
- Warehouse scales may show values to 1 decimal place

---

## 5. Japanese Tax Rates

- Standard rate: 10% (消費税 10%)
- Reduced rate: 8% (軽減税率 8%) — unlikely for plastic materials but must be handled
- Tax is applied to the subtotal, not individual line items

---

## 6. Japanese Date Formats

- Western: 2026-04-06
- Japanese era: 令和8年4月6日 (Reiwa 8 = 2026)
- Abbreviated: R8.4.6 or R08/04/06
- Always convert to YYYY-MM-DD in output

### Era Conversion Table

| Era | Kanji | Abbreviation | Start Year | Formula |
|---|---|---|---|---|
| 令和 (Reiwa) | 令和 | R | 2019 | Reiwa year + 2018 = Western year |
| 平成 (Heisei) | 平成 | H | 1989 | Heisei year + 1988 = Western year |
| 昭和 (Showa) | 昭和 | S | 1926 | Showa year + 1925 = Western year |

---

## 7. Trade-Specific Jargon

| Japanese Term | Meaning | Context |
|---|---|---|
| カタマリ | Chunks/lumps | Plastic material form — large solid pieces |
| ダンゴ | Balls/clumps | Plastic material form — rounded agglomerations |
| 粉砕 | Crushed/ground | Plastic material form — mechanically reduced |
| ペレット | Pellets | Plastic material form — processed uniform pellets |
| 国内取引進行表 | Domestic trade progress ledger | The Excel ledger this system replaces |
| 入庫票 | Warehouse tally sheet | Handwritten weight records |
| 請求書 | Invoice | Supplier billing document |
| 納品書 | Delivery slip | Document accompanying material delivery |
| 判子 | Stamp/seal | Red ink stamps on documents |

---

## 8. Maintenance

- **Owner:** Harness engineering team
- **Update trigger:** New material types, suppliers, or jargon encountered in production
- **All agents inherit this file** — changes here propagate to every agent workspace
