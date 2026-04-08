"""Tests for validation engine — Task 6.

Rules tested:
  Tally sheet: TS-001 (net=gross-tare ±0.5kg), TS-002 (positive weights), TS-003 (gross>tare)
  Invoice: INV-001 (line items sum=subtotal ±1JPY), INV-002 (amount=qty*price ±1JPY),
           INV-003 (tax=subtotal*rate ±1JPY), INV-004 (total=subtotal+tax ±1JPY)
"""
import pytest


# --- Tally Sheet Validation ---


class TestTallySheetValidation:
    def _valid_tally(self) -> dict:
        return {
            "document_type": "tally_sheet",
            "gross_weight_kg": 1520.0,
            "tare_weight_kg": 220.0,
            "net_weight_kg": 1300.0,
        }

    def test_valid_tally_passes(self):
        from veridian.services.validation import ValidationResult, ValidationService

        result = ValidationService.validate("tally_sheet", self._valid_tally())
        assert isinstance(result, ValidationResult)
        assert result.passed is True
        assert result.errors == []

    def test_ts001_net_equals_gross_minus_tare(self):
        from veridian.services.validation import ValidationService

        data = self._valid_tally()
        data["net_weight_kg"] = 1200.0  # Wrong: 1520 - 220 = 1300, not 1200

        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is False
        assert any(e["rule_id"] == "TS-001" for e in result.errors)

    def test_ts001_within_tolerance(self):
        from veridian.services.validation import ValidationService

        data = self._valid_tally()
        data["net_weight_kg"] = 1300.3  # Within ±0.5kg tolerance

        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is True

    def test_ts001_at_tolerance_boundary(self):
        from veridian.services.validation import ValidationService

        data = self._valid_tally()
        data["net_weight_kg"] = 1300.5  # Exactly at boundary — should pass

        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is True

    def test_ts002_positive_weights(self):
        from veridian.services.validation import ValidationService

        data = self._valid_tally()
        data["net_weight_kg"] = -100.0

        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is False
        assert any(e["rule_id"] == "TS-002" for e in result.errors)

    def test_ts002_zero_gross_fails(self):
        from veridian.services.validation import ValidationService

        data = self._valid_tally()
        data["gross_weight_kg"] = 0.0

        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is False
        assert any(e["rule_id"] == "TS-002" for e in result.errors)

    def test_ts002_zero_tare_ok(self):
        """Tare weight of zero is valid (TS-002 says tare >= 0)."""
        from veridian.services.validation import ValidationService

        data = {
            "document_type": "tally_sheet",
            "gross_weight_kg": 1300.0,
            "tare_weight_kg": 0.0,
            "net_weight_kg": 1300.0,
        }
        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is True

    def test_ts003_gross_greater_than_tare(self):
        from veridian.services.validation import ValidationService

        data = self._valid_tally()
        data["gross_weight_kg"] = 100.0
        data["tare_weight_kg"] = 200.0
        data["net_weight_kg"] = -100.0

        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is False
        assert any(e["rule_id"] == "TS-003" for e in result.errors)

    def test_multiple_failures_reported(self):
        from veridian.services.validation import ValidationService

        data = {
            "document_type": "tally_sheet",
            "gross_weight_kg": 100.0,
            "tare_weight_kg": 200.0,  # TS-003 fail
            "net_weight_kg": -50.0,   # TS-002 fail, TS-001 fail
        }
        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is False
        assert len(result.errors) >= 2

    def test_null_weights_fail_gracefully(self):
        from veridian.services.validation import ValidationService

        data = {
            "document_type": "tally_sheet",
            "gross_weight_kg": None,
            "tare_weight_kg": None,
            "net_weight_kg": None,
        }
        result = ValidationService.validate("tally_sheet", data)
        assert result.passed is False

    def test_error_contains_expected_and_actual(self):
        from veridian.services.validation import ValidationService

        data = self._valid_tally()
        data["net_weight_kg"] = 999.0

        result = ValidationService.validate("tally_sheet", data)
        error = next(e for e in result.errors if e["rule_id"] == "TS-001")
        assert "expected" in error
        assert "actual" in error


# --- Invoice Validation ---


class TestInvoiceValidation:
    def _valid_invoice(self) -> dict:
        return {
            "document_type": "invoice",
            "line_items": [
                {"material_type": "HDPE", "quantity_kg": 5200.0, "unit_price_jpy": 45, "amount_jpy": 234000},
                {"material_type": "ABS", "quantity_kg": 1800.0, "unit_price_jpy": 62, "amount_jpy": 111600},
            ],
            "subtotal_jpy": 345600,
            "tax_rate": 0.10,
            "tax_amount_jpy": 34560,
            "total_jpy": 380160,
        }

    def test_valid_invoice_passes(self):
        from veridian.services.validation import ValidationService

        result = ValidationService.validate("invoice", self._valid_invoice())
        assert result.passed is True
        assert result.errors == []

    def test_inv001_line_items_sum_equals_subtotal(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["subtotal_jpy"] = 999999

        result = ValidationService.validate("invoice", data)
        assert result.passed is False
        assert any(e["rule_id"] == "INV-001" for e in result.errors)

    def test_inv001_within_tolerance(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["subtotal_jpy"] = 345601  # Off by 1 JPY — within ±1

        result = ValidationService.validate("invoice", data)
        # INV-001 should pass, but INV-003/004 might fail due to cascading
        inv001_errors = [e for e in result.errors if e["rule_id"] == "INV-001"]
        assert len(inv001_errors) == 0

    def test_inv002_line_amount_equals_qty_times_price(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["line_items"][0]["amount_jpy"] = 999999

        result = ValidationService.validate("invoice", data)
        assert result.passed is False
        assert any(e["rule_id"] == "INV-002" for e in result.errors)

    def test_inv002_within_tolerance(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["line_items"][0]["amount_jpy"] = 234001  # Off by 1 JPY

        result = ValidationService.validate("invoice", data)
        inv002_errors = [e for e in result.errors if e["rule_id"] == "INV-002"]
        assert len(inv002_errors) == 0

    def test_inv003_tax_equals_subtotal_times_rate(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["tax_amount_jpy"] = 99999

        result = ValidationService.validate("invoice", data)
        assert result.passed is False
        assert any(e["rule_id"] == "INV-003" for e in result.errors)

    def test_inv004_total_equals_subtotal_plus_tax(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["total_jpy"] = 999999

        result = ValidationService.validate("invoice", data)
        assert result.passed is False
        assert any(e["rule_id"] == "INV-004" for e in result.errors)

    def test_inv004_within_tolerance(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["total_jpy"] = 380161  # Off by 1

        result = ValidationService.validate("invoice", data)
        inv004_errors = [e for e in result.errors if e["rule_id"] == "INV-004"]
        assert len(inv004_errors) == 0

    def test_empty_line_items_fails(self):
        from veridian.services.validation import ValidationService

        data = self._valid_invoice()
        data["line_items"] = []

        result = ValidationService.validate("invoice", data)
        assert result.passed is False

    def test_unknown_document_type_raises(self):
        from veridian.services.validation import ValidationService

        with pytest.raises(ValueError, match="Unknown document type"):
            ValidationService.validate("unknown", {})

    def test_eight_percent_tax_rate(self):
        from veridian.services.validation import ValidationService

        data = {
            "document_type": "invoice",
            "line_items": [
                {"material_type": "PP", "quantity_kg": 1000.0, "unit_price_jpy": 50, "amount_jpy": 50000},
            ],
            "subtotal_jpy": 50000,
            "tax_rate": 0.08,
            "tax_amount_jpy": 4000,
            "total_jpy": 54000,
        }
        result = ValidationService.validate("invoice", data)
        assert result.passed is True
