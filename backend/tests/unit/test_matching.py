"""Tests for 3-way matching service — Task 6.

Per TDD Section 10: match invoice weights against tally sheet net weights.
Weight tolerance: ±1%. Price comparison deferred to v2.
"""
import uuid
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from veridian.models.invoice import Invoice, InvoiceLineItem
from veridian.models.tally_sheet import TallySheet


def _make_invoice(
    supplier_id: uuid.UUID,
    line_items_data: list[dict],
    billing_start: date = date(2026, 3, 1),
    billing_end: date = date(2026, 3, 31),
) -> Invoice:
    inv_id = uuid.uuid4()
    inv = Invoice(
        id=inv_id,
        document_id=uuid.uuid4(),
        invoice_number="INV-TEST-001",
        invoice_date=date(2026, 3, 31),
        billing_period_start=billing_start,
        billing_period_end=billing_end,
        supplier_id=supplier_id,
        supplier_name_raw="テスト株式会社",
        subtotal_jpy=Decimal("345600"),
        tax_rate=Decimal("0.10"),
        tax_amount_jpy=Decimal("34560"),
        total_jpy=Decimal("380160"),
        match_status="pending",
    )
    inv.line_items = [
        InvoiceLineItem(
            id=uuid.uuid4(),
            invoice_id=inv_id,
            line_number=i + 1,
            material_type_raw=item["material_type"],
            quantity_kg=Decimal(str(item["quantity_kg"])),
            unit_price_jpy=Decimal(str(item["unit_price_jpy"])),
            amount_jpy=Decimal(str(item["amount_jpy"])),
        )
        for i, item in enumerate(line_items_data)
    ]
    return inv


def _make_tally(
    supplier_id: uuid.UUID,
    material_type: str,
    net_weight: float,
    tally_date: date = date(2026, 3, 15),
) -> TallySheet:
    return TallySheet(
        id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        date=tally_date,
        supplier_id=supplier_id,
        supplier_name_raw="テスト株式会社",
        material_type_raw=material_type,
        gross_weight_kg=Decimal(str(net_weight + 200)),
        tare_weight_kg=Decimal("200"),
        net_weight_kg=Decimal(str(net_weight)),
        validation_status="passed",
    )


class TestMatchingService:
    @pytest.mark.asyncio
    async def test_full_match_when_weights_within_tolerance(self):
        from veridian.services.matching import MatchingService

        supplier_id = uuid.uuid4()
        invoice = _make_invoice(supplier_id, [
            {"material_type": "HDPE", "quantity_kg": 5200.0, "unit_price_jpy": 45, "amount_jpy": 234000},
            {"material_type": "ABS", "quantity_kg": 1800.0, "unit_price_jpy": 62, "amount_jpy": 111600},
        ])

        tallies = [
            _make_tally(supplier_id, "HDPE", 2600.0, date(2026, 3, 10)),
            _make_tally(supplier_id, "HDPE", 2600.0, date(2026, 3, 20)),
            _make_tally(supplier_id, "ABS", 1800.0, date(2026, 3, 15)),
        ]

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = tallies
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = MatchingService()
        result = await service.match(invoice, mock_db)

        assert result.status == "full_match"
        assert result.weight_comparison["within_tolerance"] is True
        assert len(result.matched_tally_ids) == 3

    @pytest.mark.asyncio
    async def test_partial_match_weight_exceeds_tolerance(self):
        from veridian.services.matching import MatchingService

        supplier_id = uuid.uuid4()
        invoice = _make_invoice(supplier_id, [
            {"material_type": "HDPE", "quantity_kg": 5200.0, "unit_price_jpy": 45, "amount_jpy": 234000},
        ])

        # Tallies add up to 4800, invoice says 5200 — 7.7% off, exceeds ±1%
        tallies = [
            _make_tally(supplier_id, "HDPE", 2400.0, date(2026, 3, 10)),
            _make_tally(supplier_id, "HDPE", 2400.0, date(2026, 3, 20)),
        ]

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = tallies
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = MatchingService()
        result = await service.match(invoice, mock_db)

        assert result.status == "partial_match"
        assert result.weight_comparison["within_tolerance"] is False

    @pytest.mark.asyncio
    async def test_no_match_when_no_tallies_found(self):
        from veridian.services.matching import MatchingService

        supplier_id = uuid.uuid4()
        invoice = _make_invoice(supplier_id, [
            {"material_type": "HDPE", "quantity_kg": 5200.0, "unit_price_jpy": 45, "amount_jpy": 234000},
        ])

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = MatchingService()
        result = await service.match(invoice, mock_db)

        assert result.status == "no_match"
        assert len(result.matched_tally_ids) == 0

    @pytest.mark.asyncio
    async def test_weight_comparison_fields(self):
        from veridian.services.matching import MatchingService

        supplier_id = uuid.uuid4()
        invoice = _make_invoice(supplier_id, [
            {"material_type": "HDPE", "quantity_kg": 1000.0, "unit_price_jpy": 50, "amount_jpy": 50000},
        ])

        tallies = [_make_tally(supplier_id, "HDPE", 995.0, date(2026, 3, 15))]

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = tallies
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = MatchingService()
        result = await service.match(invoice, mock_db)

        wc = result.weight_comparison
        assert "invoice_total_kg" in wc
        assert "tally_total_kg" in wc
        assert "discrepancy_kg" in wc
        assert "discrepancy_pct" in wc
        assert "within_tolerance" in wc
        assert wc["invoice_total_kg"] == 1000.0
        assert wc["tally_total_kg"] == 995.0

    @pytest.mark.asyncio
    async def test_weight_at_one_percent_boundary_passes(self):
        """Exactly 1% discrepancy should be within tolerance."""
        from veridian.services.matching import MatchingService

        supplier_id = uuid.uuid4()
        invoice = _make_invoice(supplier_id, [
            {"material_type": "HDPE", "quantity_kg": 1000.0, "unit_price_jpy": 50, "amount_jpy": 50000},
        ])

        # 990 kg = exactly 1% under 1000
        tallies = [_make_tally(supplier_id, "HDPE", 990.0, date(2026, 3, 15))]

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = tallies
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = MatchingService()
        result = await service.match(invoice, mock_db)

        assert result.weight_comparison["within_tolerance"] is True

    @pytest.mark.asyncio
    async def test_match_result_has_discrepancies_list(self):
        from veridian.services.matching import MatchResult, MatchingService

        supplier_id = uuid.uuid4()
        invoice = _make_invoice(supplier_id, [
            {"material_type": "HDPE", "quantity_kg": 5200.0, "unit_price_jpy": 45, "amount_jpy": 234000},
        ])

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = MatchingService()
        result = await service.match(invoice, mock_db)

        assert isinstance(result, MatchResult)
        assert isinstance(result.discrepancies, list)
