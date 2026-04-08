"""Mock extraction results for each document type.

Used when BEDROCK_ENABLED=false. Contains realistic Japanese supplier names,
material types, weights, prices, and mixed confidence scores (some high,
some low to test HITL routing).
"""

TALLY_SHEET_STUB: dict = {
    "document_type": "tally_sheet",
    "date": "2026-03-28",
    "supplier_name": "山田プラスチック工業株式会社",
    "supplier_code": "SUP-001",
    "material_type": "HDPE",
    "material_form": "カタマリ",
    "gross_weight_kg": 1520.0,
    "tare_weight_kg": 220.0,
    "net_weight_kg": 1300.0,
    "vehicle_number": "品川 300 あ 1234",
    "notes": "午前入庫分",
    "confidence_scores": {
        "date": 0.95,
        "supplier_name": 0.92,
        "supplier_code": 0.60,  # Low — handwritten, partially illegible
        "material_type": 0.98,
        "material_form": 0.88,
        "gross_weight_kg": 0.94,
        "tare_weight_kg": 0.93,
        "net_weight_kg": 0.91,
        "vehicle_number": 0.55,  # Low — blurry section of document
        "notes": 0.70,
    },
}

INVOICE_STUB: dict = {
    "document_type": "invoice",
    "invoice_number": "INV-2026-0328",
    "invoice_date": "2026-03-31",
    "billing_period_start": "2026-03-01",
    "billing_period_end": "2026-03-31",
    "supplier_name": "山田プラスチック工業株式会社",
    "supplier_code": "SUP-001",
    "line_items": [
        {
            "material_type": "HDPE",
            "material_form": "カタマリ",
            "quantity_kg": 5200.0,
            "unit_price_jpy": 45,
            "amount_jpy": 234000,
        },
        {
            "material_type": "ABS",
            "material_form": "粉砕",
            "quantity_kg": 1800.0,
            "unit_price_jpy": 62,
            "amount_jpy": 111600,
        },
    ],
    "subtotal_jpy": 345600,
    "tax_rate": 0.10,
    "tax_amount_jpy": 34560,
    "total_jpy": 380160,
    "confidence_scores": {
        "invoice_number": 0.97,
        "invoice_date": 0.95,
        "billing_period_start": 0.90,
        "billing_period_end": 0.90,
        "supplier_name": 0.93,
        "supplier_code": 0.65,  # Low — faded print
        "line_items": 0.88,
        "subtotal_jpy": 0.96,
        "tax_rate": 0.99,
        "tax_amount_jpy": 0.96,
        "total_jpy": 0.97,
    },
}

DELIVERY_SLIP_STUB: dict = {
    "document_type": "delivery_slip",
    "delivery_slip_number": "DS-2026-0328-001",
    "delivery_date": "2026-03-28",
    "supplier_name": "山田プラスチック工業株式会社",
    "supplier_code": "SUP-001",
    "material_type": "HDPE",
    "material_form": "カタマリ",
    "delivered_weight_kg": 1305.0,
    "notes": None,
    "confidence_scores": {
        "delivery_slip_number": 0.94,
        "delivery_date": 0.96,
        "supplier_name": 0.91,
        "supplier_code": 0.58,  # Low — unclear handwriting
        "material_type": 0.95,
        "material_form": 0.85,
        "delivered_weight_kg": 0.92,
        "notes": 0.50,  # Low — empty/ambiguous
    },
}

# Mapping for quick lookup by document type
STUBS: dict[str, dict] = {
    "tally_sheet": TALLY_SHEET_STUB,
    "invoice": INVOICE_STUB,
    "delivery_slip": DELIVERY_SLIP_STUB,
}
