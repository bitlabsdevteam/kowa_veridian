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


def _make_openai_completion(response_json: str) -> MagicMock:
    """Helper: build a mock OpenAI-compatible ChatCompletion."""
    mock_choice = MagicMock()
    mock_choice.message.content = response_json
    mock_completion = MagicMock()
    mock_completion.choices = [mock_choice]
    return mock_completion


def _make_anthropic_response(response_json: str) -> MagicMock:
    """Helper: build a mock Anthropic Messages response."""
    mock_text_block = MagicMock()
    mock_text_block.text = response_json
    mock_resp = MagicMock()
    mock_resp.content = [mock_text_block]
    return mock_resp


SAMPLE_TALLY_JSON = json.dumps({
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

SAMPLE_TALLY_SHORT_JSON = json.dumps({
    "document_type": "tally_sheet",
    "date": "2026-04-01",
    "supplier_name": "テスト",
    "confidence_scores": {"date": 0.9},
})


def _mock_s3():
    mock = MagicMock()
    mock.get_object = MagicMock(return_value={
        "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
    })
    return mock


class TestExtractionService:
    def test_stub_mode_returns_tally_sheet_data(self):
        from veridian.services.extraction import ExtractionService

        service = ExtractionService(s3_client=MagicMock(), ai_enabled=False)
        result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert "gross_weight_kg" in result
        assert "confidence_scores" in result

    def test_stub_mode_returns_invoice_data(self):
        from veridian.services.extraction import ExtractionService

        service = ExtractionService(s3_client=MagicMock(), ai_enabled=False)
        result = service.extract("invoice", "bucket", "key.jpg")

        assert result["document_type"] == "invoice"
        assert "line_items" in result
        assert "total_jpy" in result

    def test_stub_mode_returns_delivery_slip_data(self):
        from veridian.services.extraction import ExtractionService

        service = ExtractionService(s3_client=MagicMock(), ai_enabled=False)
        result = service.extract("delivery_slip", "bucket", "key.jpg")

        assert result["document_type"] == "delivery_slip"
        assert "delivered_weight_kg" in result

    def test_unknown_document_type_raises(self):
        from veridian.services.extraction import ExtractionService

        service = ExtractionService(s3_client=MagicMock(), ai_enabled=False)
        with pytest.raises(ValueError, match="Unknown document type"):
            service.extract("unknown_type", "bucket", "key.jpg")

    def test_openai_mode_calls_chat_completions(self):
        from veridian.services.extraction import ExtractionService

        with patch("veridian.services.extraction.openai") as mock_openai_mod:
            mock_client = MagicMock()
            mock_openai_mod.OpenAI.return_value = mock_client
            mock_client.chat.completions.create.return_value = _make_openai_completion(SAMPLE_TALLY_JSON)

            service = ExtractionService(
                s3_client=_mock_s3(),
                ai_enabled=True,
                fallback_order=["openai"],
                openai_api_key="test-key",
            )
            result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert result["supplier_name"] == "テスト株式会社"
        mock_client.chat.completions.create.assert_called_once()

    def test_anthropic_fallback_on_openai_failure(self):
        from veridian.services.extraction import ExtractionService

        with (
            patch("veridian.services.extraction.openai") as mock_openai_mod,
            patch("veridian.services.extraction.anthropic") as mock_anthropic_mod,
            patch("veridian.services.extraction.time.sleep"),
        ):
            mock_openai_client = MagicMock()
            mock_openai_mod.OpenAI.return_value = mock_openai_client
            mock_openai_client.chat.completions.create.side_effect = Exception("OpenAI down")

            mock_anthropic_client = MagicMock()
            mock_anthropic_mod.Anthropic.return_value = mock_anthropic_client
            mock_anthropic_client.messages.create.return_value = _make_anthropic_response(SAMPLE_TALLY_SHORT_JSON)

            service = ExtractionService(
                s3_client=_mock_s3(),
                ai_enabled=True,
                fallback_order=["openai", "anthropic"],
                openai_api_key="test-key",
                anthropic_api_key="test-key",
            )
            result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert mock_openai_client.chat.completions.create.call_count == 3
        mock_anthropic_client.messages.create.assert_called_once()

    def test_openrouter_provider_calls_with_correct_base_url(self):
        from veridian.services.extraction import ExtractionService

        with patch("veridian.services.extraction.openai") as mock_openai_mod:
            mock_client = MagicMock()
            mock_openai_mod.OpenAI.return_value = mock_client
            mock_client.chat.completions.create.return_value = _make_openai_completion(SAMPLE_TALLY_SHORT_JSON)

            service = ExtractionService(
                s3_client=_mock_s3(),
                ai_enabled=True,
                fallback_order=["openrouter"],
                openrouter_api_key="test-or-key",
                openrouter_model="google/gemma-3-27b-it",
            )
            result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        mock_openai_mod.OpenAI.assert_called_once_with(
            base_url="https://openrouter.ai/api/v1",
            api_key="test-or-key",
        )
        mock_client.chat.completions.create.assert_called_once()

    def test_openrouter_fallback_on_openai_and_anthropic_failure(self):
        from veridian.services.extraction import ExtractionService

        with (
            patch("veridian.services.extraction.openai") as mock_openai_mod,
            patch("veridian.services.extraction.anthropic") as mock_anthropic_mod,
            patch("veridian.services.extraction.time.sleep"),
        ):
            # OpenAI fails
            mock_openai_client = MagicMock()
            mock_openai_mod.OpenAI.return_value = mock_openai_client
            mock_openai_client.chat.completions.create.side_effect = Exception("OpenAI down")

            # Anthropic fails
            mock_anthropic_client = MagicMock()
            mock_anthropic_mod.Anthropic.return_value = mock_anthropic_client
            mock_anthropic_client.messages.create.side_effect = Exception("Anthropic down")

            # OpenRouter succeeds (uses openai.OpenAI under the hood)
            # Reset OpenAI mock to succeed on the third client instantiation (OpenRouter)
            openrouter_client = MagicMock()
            openrouter_client.chat.completions.create.return_value = _make_openai_completion(SAMPLE_TALLY_SHORT_JSON)

            # First call → OpenAI client (fails), second call → OpenRouter client (succeeds)
            mock_openai_mod.OpenAI.side_effect = [mock_openai_client, openrouter_client]

            service = ExtractionService(
                s3_client=_mock_s3(),
                ai_enabled=True,
                fallback_order=["openai", "anthropic", "openrouter"],
                openai_api_key="test-key",
                anthropic_api_key="test-key",
                openrouter_api_key="test-or-key",
            )
            result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert mock_openai_client.chat.completions.create.call_count == 3  # 3 retries
        assert mock_anthropic_client.messages.create.call_count == 3  # 3 retries
        openrouter_client.chat.completions.create.assert_called_once()

    def test_localhost_provider_uses_custom_base_url(self):
        from veridian.services.extraction import ExtractionService

        with patch("veridian.services.extraction.openai") as mock_openai_mod:
            mock_client = MagicMock()
            mock_openai_mod.OpenAI.return_value = mock_client
            mock_client.chat.completions.create.return_value = _make_openai_completion(SAMPLE_TALLY_SHORT_JSON)

            service = ExtractionService(
                s3_client=_mock_s3(),
                ai_enabled=True,
                fallback_order=["localhost"],
                localhost_url="http://localhost:11434/v1",
                localhost_model="gemma4",
            )
            result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        mock_openai_mod.OpenAI.assert_called_once_with(
            base_url="http://localhost:11434/v1",
            api_key="not-needed",
        )

    def test_retry_on_failure_within_provider(self):
        from veridian.services.extraction import ExtractionService

        with (
            patch("veridian.services.extraction.openai") as mock_openai_mod,
            patch("veridian.services.extraction.time.sleep"),
        ):
            mock_client = MagicMock()
            mock_openai_mod.OpenAI.return_value = mock_client
            mock_client.chat.completions.create.side_effect = [
                Exception("Throttling"),
                Exception("Throttling"),
                _make_openai_completion(SAMPLE_TALLY_SHORT_JSON),
            ]

            service = ExtractionService(
                s3_client=_mock_s3(),
                ai_enabled=True,
                fallback_order=["openai"],
                openai_api_key="test-key",
            )
            result = service.extract("tally_sheet", "bucket", "key.jpg")

        assert result["document_type"] == "tally_sheet"
        assert mock_client.chat.completions.create.call_count == 3

    def test_all_providers_exhausted_raises(self):
        from veridian.services.extraction import ExtractionService

        with (
            patch("veridian.services.extraction.openai") as mock_openai_mod,
            patch("veridian.services.extraction.anthropic") as mock_anthropic_mod,
            patch("veridian.services.extraction.time.sleep"),
        ):
            mock_openai_client = MagicMock()
            mock_openai_mod.OpenAI.return_value = mock_openai_client
            mock_openai_client.chat.completions.create.side_effect = Exception("down")

            mock_anthropic_client = MagicMock()
            mock_anthropic_mod.Anthropic.return_value = mock_anthropic_client
            mock_anthropic_client.messages.create.side_effect = Exception("down")

            service = ExtractionService(
                s3_client=_mock_s3(),
                ai_enabled=True,
                fallback_order=["openai", "anthropic", "openrouter", "localhost"],
                openai_api_key="test-key",
                anthropic_api_key="test-key",
                openrouter_api_key="test-key",
            )

            with pytest.raises(RuntimeError, match="All AI providers failed"):
                service.extract("tally_sheet", "bucket", "key.jpg")

    def test_extract_returns_deep_copy_of_stub(self):
        """Ensure each call returns independent data (not shared reference)."""
        from veridian.services.extraction import ExtractionService

        service = ExtractionService(s3_client=MagicMock(), ai_enabled=False)
        result1 = service.extract("tally_sheet", "bucket", "key1.jpg")
        result2 = service.extract("tally_sheet", "bucket", "key2.jpg")

        result1["supplier_name"] = "MODIFIED"
        assert result2["supplier_name"] != "MODIFIED"
