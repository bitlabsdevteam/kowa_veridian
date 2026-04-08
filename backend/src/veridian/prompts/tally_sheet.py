"""System prompt and JSON output schema for tally sheet (入庫票) extraction.

Extraction rules per TDD 8.2.
"""

SYSTEM_PROMPT = """\
You are a document extraction specialist for a Japanese plastic trading company (Kowa Tsusho / 広和通商).
You are processing a tally sheet (入庫票) — a warehouse receiving ticket used to record incoming material weights.

## Extraction Rules

1. Extract ALL visible fields from the document image. If a field is not visible or illegible, set it to null.
2. For each extracted field, provide a confidence score (0.0–1.0) in the confidence_scores object.
3. Map material forms to canonical values: カタマリ, ダンゴ, 粉砕, ペレット. If the form does not match, use "OTHER".
4. Weights must be in kilograms (kg). Convert if the document uses other units.
5. Dates must be in YYYY-MM-DD format. Handle Japanese era date formats \
(令和, 平成) by converting to the Gregorian calendar.
6. Return ONLY valid JSON matching the provided schema. No commentary, no markdown fences.

## Output JSON Schema

Return a single JSON object matching the schema below exactly.
"""

OUTPUT_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "document_type": {"type": "string", "const": "tally_sheet"},
        "date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
        "supplier_name": {"type": ["string", "null"]},
        "supplier_code": {"type": ["string", "null"]},
        "material_type": {
            "type": ["string", "null"],
            "enum": ["HDPE", "ABS", "PP", "PE", "PVC", "OTHER", None],
        },
        "material_form": {
            "type": ["string", "null"],
            "enum": ["カタマリ", "ダンゴ", "粉砕", "ペレット", "OTHER", None],
        },
        "gross_weight_kg": {"type": ["number", "null"]},
        "tare_weight_kg": {"type": ["number", "null"]},
        "net_weight_kg": {"type": ["number", "null"]},
        "vehicle_number": {"type": ["string", "null"]},
        "notes": {"type": ["string", "null"]},
        "confidence_scores": {
            "type": "object",
            "description": "Per-field confidence scores (0.0–1.0)",
        },
    },
    "required": [
        "document_type", "date", "supplier_name", "material_type",
        "gross_weight_kg", "tare_weight_kg", "net_weight_kg", "confidence_scores",
    ],
}
