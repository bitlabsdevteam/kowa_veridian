"""Tests for AI extraction service — Task 5."""
import json
from unittest.mock import MagicMock, patch

import pytest


# --- Extraction Stubs ---


class TestExtractionStubs:
    def test_tally_sheet_stub_has_required_fields(self):
        from veridian.services.extraction_stubs import TALLY_SHEET_STUB

        assert TALLY_SHEET_STUB["document_type"] == "tally_sheet"
        assert "date" in TALLY_SHEET_STUB
        assert "supplier_name" in TALLY_SHEET_STUB
        assert "material_type" in TALLY_SHEET_STUB
        assert "material_form" in TALLY_SHEET_STUB
        assert "gross_weight_kg" in TALLY_SHEET_STUB
        assert "tare_weight_kg" in TALLY_SHEET_STUB
        assert "net_weight_kg" in TALLY_SHEET_STUB
        assert "confidence_scores" in TALLY_SHEET_STUB

    def test_tally_sheet_stub_weights_are_consistent(self):
        from veridian.services.extraction_stubs import TALLY_SHEET_STUB

        expected_net = TALLY_SHEET_STUB["gross_weight_kg"] - TALLY_SHEET_STUB["tare_weight_kg"]
        assert abs(TALLY_SHEET_STUB["net_weight_kg"] - expected_net) < 0.5

    def test_invoice_stub_has_required_fields(self):
        from veridian.services.extraction_stubs import INVOICE_STUB

        assert INVOICE_STUB["document_type"] == "invoice"
        assert "invoice_number" in INVOICE_STUB
        assert "invoice_date" in INVOICE_STUB
        assert "supplier_name" in INVOICE_STUB
        assert "line_items" in INVOICE_STUB
        assert len(INVOICE_STUB["line_items"]) > 0
        assert "subtotal_jpy" in INVOICE_STUB
        assert "tax_rate" in INVOICE_STUB
        assert "tax_amount_jpy" in INVOICE_STUB
        assert "total_jpy" in INVOICE_STUB
        assert "confidence_scores" in INVOICE_STUB

    def test_invoice_stub_line_items_have_fields(self):
        from veridian.services.extraction_stubs import INVOICE_STUB

        item = INVOICE_STUB["line_items"][0]
        assert "material_type" in item
        assert "quantity_kg" in item
        assert "unit_price_jpy" in item
        assert "amount_jpy" in item

    def test_delivery_slip_stub_has_required_fields(self):
        from veridian.services.extraction_stubs import DELIVERY_SLIP_STUB

        assert DELIVERY_SLIP_STUB["document_type"] == "delivery_slip"
        assert "delivery_slip_number" in DELIVERY_SLIP_STUB
        assert "delivery_date" in DELIVERY_SLIP_STUB
        assert "supplier_name" in DELIVERY_SLIP_STUB
        assert "delivered_weight_kg" in DELIVERY_SLIP_STUB
        assert "confidence_scores" in DELIVERY_SLIP_STUB

    def test_stubs_have_mixed_confidence_scores(self):
        """Some fields should have low confidence to test HITL routing."""
        from veridian.services.extraction_stubs import TALLY_SHEET_STUB

        scores = TALLY_SHEET_STUB["confidence_scores"]
        values = list(scores.values())
        assert any(v >= 0.9 for v in values), "Should have at least one high confidence field"
        assert any(v < 0.7 for v in values), "Should have at least one low confidence field for HITL testing"


# --- Prompt Templates ---


class TestPromptTemplates:
    def test_tally_sheet_prompt_exists(self):
        from veridian.prompts.tally_sheet import SYSTEM_PROMPT, OUTPUT_SCHEMA

        assert "入庫票" in SYSTEM_PROMPT
        assert "tally_sheet" in json.dumps(OUTPUT_SCHEMA)
        assert "gross_weight_kg" in json.dumps(OUTPUT_SCHEMA)

    def test_invoice_prompt_exists(self):
        from veridian.prompts.invoice import SYSTEM_PROMPT, OUTPUT_SCHEMA

        assert "請求書" in SYSTEM_PROMPT
        assert "invoice" in json.dumps(OUTPUT_SCHEMA)
        assert "line_items" in json.dumps(OUTPUT_SCHEMA)

    def test_delivery_slip_prompt_exists(self):
        from veridian.prompts.delivery_slip import SYSTEM_PROMPT, OUTPUT_SCHEMA

        assert "納品書" in SYSTEM_PROMPT
        assert "delivery_slip" in json.dumps(OUTPUT_SCHEMA)
        assert "delivered_weight_kg" in json.dumps(OUTPUT_SCHEMA)

    def test_prompts_contain_extraction_rules(self):
        from veridian.prompts.tally_sheet import SYSTEM_PROMPT

        # Should reference key extraction rules from TDD 8.2
        assert "confidence" in SYSTEM_PROMPT.lower()
        assert "JSON" in SYSTEM_PROMPT
        assert "kg" in SYSTEM_PROMPT.lower() or "kilogram" in SYSTEM_PROMPT.lower()

    def test_prompts_mention_japanese_dates(self):
        from veridian.prompts.tally_sheet import SYSTEM_PROMPT

        assert "YYYY-MM-DD" in SYSTEM_PROMPT
        assert "令和" in SYSTEM_PROMPT or "Japanese" in SYSTEM_PROMPT


# --- ExtractionService ---


class TestExtractionService:
    def test_stub_mode_returns_tally_sheet_data(self):
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })

        service = ExtractionService(
            s3_client=mock_s3,
            bedrock_enabled=False,
        )
        result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert "gross_weight_kg" in result
        assert "confidence_scores" in result

    def test_stub_mode_returns_invoice_data(self):
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })

        service = ExtractionService(s3_client=mock_s3, bedrock_enabled=False)
        result = service.extract("invoice", "bucket", "key.jpg")

        assert result["document_type"] == "invoice"
        assert "line_items" in result
        assert "total_jpy" in result

    def test_stub_mode_returns_delivery_slip_data(self):
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })

        service = ExtractionService(s3_client=mock_s3, bedrock_enabled=False)
        result = service.extract("delivery_slip", "bucket", "key.jpg")

        assert result["document_type"] == "delivery_slip"
        assert "delivered_weight_kg" in result

    def test_unknown_document_type_raises(self):
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        service = ExtractionService(s3_client=mock_s3, bedrock_enabled=False)

        with pytest.raises(ValueError, match="Unknown document type"):
            service.extract("unknown_type", "bucket", "key.jpg")

    def test_bedrock_mode_calls_invoke_model(self):
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })
        mock_bedrock = MagicMock()

        # Bedrock returns valid JSON in its response
        mock_response_body = json.dumps({
            "document_type": "tally_sheet",
            "date": "2026-04-01",
            "supplier_name": "テスト株式会社",
            "supplier_code": "SUP001",
            "material_type": "HDPE",
            "material_form": "カタマリ",
            "gross_weight_kg": 1500.0,
            "tare_weight_kg": 200.0,
            "net_weight_kg": 1300.0,
            "vehicle_number": "品川 300 あ 1234",
            "notes": None,
            "confidence_scores": {
                "date": 0.95,
                "supplier_name": 0.90,
                "gross_weight_kg": 0.85,
                "tare_weight_kg": 0.85,
                "net_weight_kg": 0.85,
            },
        })
        mock_bedrock.invoke_model = MagicMock(return_value={
            "body": MagicMock(read=MagicMock(return_value=json.dumps({
                "content": [{"type": "text", "text": mock_response_body}],
            }).encode())),
        })

        service = ExtractionService(
            s3_client=mock_s3,
            bedrock_enabled=True,
            bedrock_client=mock_bedrock,
            bedrock_model_id="anthropic.claude-sonnet-4-20250514",
        )
        result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert result["supplier_name"] == "テスト株式会社"
        mock_bedrock.invoke_model.assert_called_once()

    def test_bedrock_retry_on_failure(self):
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })
        mock_bedrock = MagicMock()

        # Fail twice, succeed on third attempt
        valid_response = json.dumps({
            "content": [{"type": "text", "text": json.dumps({
                "document_type": "tally_sheet",
                "date": "2026-04-01",
                "supplier_name": "テスト",
                "confidence_scores": {"date": 0.9},
            })}],
        }).encode()

        mock_bedrock.invoke_model = MagicMock(side_effect=[
            Exception("Throttling"),
            Exception("Throttling"),
            {"body": MagicMock(read=MagicMock(return_value=valid_response))},
        ])

        service = ExtractionService(
            s3_client=mock_s3,
            bedrock_enabled=True,
            bedrock_client=mock_bedrock,
            bedrock_model_id="anthropic.claude-sonnet-4-20250514",
        )

        with patch("veridian.services.extraction.time.sleep"):  # Skip actual sleep
            result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert mock_bedrock.invoke_model.call_count == 3

    def test_bedrock_exhausts_retries_raises(self):
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })
        mock_bedrock = MagicMock()
        mock_bedrock.invoke_model = MagicMock(side_effect=Exception("Persistent failure"))

        service = ExtractionService(
            s3_client=mock_s3,
            bedrock_enabled=True,
            bedrock_client=mock_bedrock,
            bedrock_model_id="anthropic.claude-sonnet-4-20250514",
        )

        with patch("veridian.services.extraction.time.sleep"):
            with pytest.raises(Exception, match="Persistent failure"):
                service.extract("tally_sheet", "bucket", "key.jpg")

        assert mock_bedrock.invoke_model.call_count == 3

    def test_extract_returns_deep_copy_of_stub(self):
        """Ensure each call returns independent data (not shared reference)."""
        from veridian.services.extraction import ExtractionService

        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })

        service = ExtractionService(s3_client=mock_s3, bedrock_enabled=False)
        result1 = service.extract("tally_sheet", "bucket", "key1.jpg")
        result2 = service.extract("tally_sheet", "bucket", "key2.jpg")

        result1["supplier_name"] = "MODIFIED"
        assert result2["supplier_name"] != "MODIFIED"
