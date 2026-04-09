# SKILL.md - Ingestion Agent Capabilities

> **Purpose:** Defines the two skills this agent performs: image quality assessment and document classification.

---

## 1. Skill Registry

| Skill ID | Name | Input | Output |
|---|---|---|---|
| `assess_quality` | Image Quality Assessment | Raw image bytes | `QualityResult` |
| `classify_document` | Document Classification | Image bytes + filename | `ClassificationResult` |

---

## 2. Skill: Image Quality Assessment (`assess_quality`)

### 2.1 Input

- `image_bytes`: Raw file bytes from S3
- `mime_type`: File MIME type

### 2.2 Output Contract

```json
{
  "overall_score": 0.0-1.0,
  "passed": true/false,
  "rejection_reason": "string | null",
  "details": {
    "resolution": {"width": int, "height": int, "passed": bool},
    "blur_score": {"variance": float, "passed": bool},
    "brightness": {"mean": float, "passed": bool},
    "file_size": {"bytes": int, "passed": bool},
    "file_integrity": {"valid": bool}
  }
}
```

### 2.3 Processing Order

1. File integrity (valid headers)
2. File size (50KB - 10MB)
3. Resolution (min 1024x768)
4. Blur detection (Laplacian variance > 100)
5. Brightness (mean pixel 50-240)

Stop at first failure — no need to run all checks if file is corrupt.

---

## 3. Skill: Document Classification (`classify_document`)

### 3.1 Input

- `image_bytes`: Raw file bytes from S3
- `filename`: Original filename (used for stub mode)
- `ai_enabled`: Whether to use AI vision model or filename-based stub

### 3.2 Output Contract

```json
{
  "document_type": "tally_sheet | invoice | delivery_slip | null",
  "confidence": 0.0-1.0
}
```

### 3.3 Stub Mode (Local Dev)

When `AI_ENABLED=false`:
- `tally_*` filename → `tally_sheet` (confidence 0.95)
- `invoice_*` filename → `invoice` (confidence 0.95)
- Otherwise → `delivery_slip` (confidence 0.95)

### 3.4 AI Vision Mode (Production)

- Uses lightweight classification-only prompt (not full extraction)
- Temperature: 0.0
- Minimum confidence threshold: 0.80

---

## 4. Skill Versioning

| Skill | Version | Last Updated |
|---|---|---|
| `assess_quality` | 1.0 | 2026-04-06 |
| `classify_document` | 1.0 | 2026-04-06 |
