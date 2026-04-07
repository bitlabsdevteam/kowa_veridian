"""Tests for document classification service — Task 4."""
import pytest


class TestClassifyDocument:
    def test_tally_filename_returns_tally_sheet(self):
        from veridian.services.classification import ClassificationResult, classify_document

        result = classify_document(b"fake-image", filename="tally_20260401.jpg", bedrock_enabled=False)

        assert isinstance(result, ClassificationResult)
        assert result.document_type == "tally_sheet"
        assert result.confidence >= 0.0

    def test_invoice_filename_returns_invoice(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="invoice_march_2026.pdf", bedrock_enabled=False)
        assert result.document_type == "invoice"

    def test_delivery_filename_returns_delivery_slip(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="delivery_slip_001.jpg", bedrock_enabled=False)
        assert result.document_type == "delivery_slip"

    def test_unknown_filename_returns_delivery_slip_default(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="IMG_20260401.jpg", bedrock_enabled=False)
        assert result.document_type == "delivery_slip"

    def test_case_insensitive_filename(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="TALLY_Sheet_001.JPG", bedrock_enabled=False)
        assert result.document_type == "tally_sheet"

    def test_japanese_tally_filename(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="入庫票_20260401.jpg", bedrock_enabled=False)
        assert result.document_type == "tally_sheet"

    def test_japanese_invoice_filename(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="請求書_20260401.pdf", bedrock_enabled=False)
        assert result.document_type == "invoice"

    def test_japanese_delivery_filename(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="納品書_20260401.jpg", bedrock_enabled=False)
        assert result.document_type == "delivery_slip"

    def test_stub_confidence_below_one(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="tally_001.jpg", bedrock_enabled=False)
        assert 0.0 <= result.confidence <= 1.0

    def test_result_has_method_field(self):
        from veridian.services.classification import classify_document

        result = classify_document(b"fake-image", filename="tally_001.jpg", bedrock_enabled=False)
        assert result.method == "filename_stub"
