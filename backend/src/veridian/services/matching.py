"""3-way matching service per TDD Section 10.

Compares invoice weights against tally sheet net weights.
Weight tolerance: ±1%. Price comparison against master price list deferred to v2.
"""
import uuid
from dataclasses import dataclass, field
from datetime import timedelta

import structlog
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from veridian.models.invoice import Invoice
from veridian.models.tally_sheet import TallySheet

logger = structlog.get_logger()

WEIGHT_TOLERANCE_PCT = 1.0  # ±1%
DATE_TOLERANCE_DAYS = 3


@dataclass
class MatchResult:
    status: str  # full_match | partial_match | no_match
    weight_comparison: dict = field(default_factory=dict)
    matched_tally_ids: list[uuid.UUID] = field(default_factory=list)
    discrepancies: list[str] = field(default_factory=list)


class MatchingService:
    async def match(self, invoice: Invoice, db: AsyncSession) -> MatchResult:
        """Match an invoice against tally sheets by supplier, date range, and material."""
        log = logger.bind(invoice_id=str(invoice.id))

        # Calculate total invoice weight from line items
        invoice_total_kg = float(sum(
            float(item.quantity_kg or 0) for item in invoice.line_items
        ))

        # Find matching tally sheets
        tallies = await self._find_matching_tallies(invoice, db)

        if not tallies:
            log.info("no_matching_tallies")
            return MatchResult(
                status="no_match",
                weight_comparison={
                    "invoice_total_kg": invoice_total_kg,
                    "tally_total_kg": 0.0,
                    "discrepancy_kg": invoice_total_kg,
                    "discrepancy_pct": 100.0,
                    "within_tolerance": False,
                },
                matched_tally_ids=[],
                discrepancies=["No matching tally sheets found for invoice period"],
            )

        # Sum tally net weights
        tally_total_kg = float(sum(float(t.net_weight_kg or 0) for t in tallies))
        matched_ids = [t.id for t in tallies]

        # Weight comparison
        discrepancy_kg = abs(invoice_total_kg - tally_total_kg)
        discrepancy_pct = (
            (discrepancy_kg / invoice_total_kg * 100) if invoice_total_kg > 0 else 0.0
        )
        within_tolerance = discrepancy_pct <= WEIGHT_TOLERANCE_PCT

        weight_comparison = {
            "invoice_total_kg": invoice_total_kg,
            "tally_total_kg": tally_total_kg,
            "discrepancy_kg": round(discrepancy_kg, 2),
            "discrepancy_pct": round(discrepancy_pct, 2),
            "within_tolerance": within_tolerance,
        }

        # Determine status per TDD 10.2
        discrepancies: list[str] = []
        if within_tolerance:
            status = "full_match"
        else:
            status = "partial_match"
            discrepancies.append(
                f"Weight discrepancy: {discrepancy_kg:.2f} kg "
                f"({discrepancy_pct:.2f}%, tolerance ±{WEIGHT_TOLERANCE_PCT}%)"
            )

        log.info(
            "match_complete",
            status=status,
            invoice_kg=invoice_total_kg,
            tally_kg=tally_total_kg,
            discrepancy_pct=round(discrepancy_pct, 2),
        )

        return MatchResult(
            status=status,
            weight_comparison=weight_comparison,
            matched_tally_ids=matched_ids,
            discrepancies=discrepancies,
        )

    async def _find_matching_tallies(
        self, invoice: Invoice, db: AsyncSession,
    ) -> list[TallySheet]:
        """Query tally sheets matching supplier + date range."""
        if not invoice.supplier_id:
            return []

        # Date range: billing period ± tolerance days
        start = end = None
        if invoice.billing_period_start:
            start = invoice.billing_period_start - timedelta(days=DATE_TOLERANCE_DAYS)
        if invoice.billing_period_end:
            end = invoice.billing_period_end + timedelta(days=DATE_TOLERANCE_DAYS)

        conditions = [
            TallySheet.supplier_id == invoice.supplier_id,
            TallySheet.validation_status == "passed",
        ]
        if start:
            conditions.append(TallySheet.date >= start)
        if end:
            conditions.append(TallySheet.date <= end)

        stmt = select(TallySheet).where(and_(*conditions))
        result = await db.execute(stmt)
        return list(result.scalars().all())
