"""LangGraph node functions for the VERIDIAN orchestrator pipeline.

Each node receives the current VERIDIANState and returns a partial state update.
Dependencies (S3, DB, services) are injected via module-level factory functions
that can be patched in tests.
"""
import uuid
from datetime import date as date_type
from decimal import Decimal

import structlog

from veridian.orchestrator.state import VERIDIANState

logger = structlog.get_logger()

# --- Dependency injection points (patched in tests) ---

_extraction_service = None
_db_session = None
_matching_service = None


def _get_extraction_service():
    """Return the ExtractionService instance. Override in tests."""
    if _extraction_service is not None:
        return _extraction_service
    raise RuntimeError("ExtractionService not configured. Call set_extraction_service() first.")


def _get_db_session():
    """Return the async DB session. Override in tests."""
    if _db_session is not None:
        return _db_session
    raise RuntimeError("DB session not configured.")


def _get_matching_service():
    """Return the MatchingService instance. Override in tests."""
    if _matching_service is not None:
        return _matching_service
    from veridian.services.matching import MatchingService
    return MatchingService()


async def _get_invoice_for_match(document_id: str):
    """Load invoice with line items for matching. Override in tests."""
    db = _get_db_session()
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from veridian.models.invoice import Invoice
    stmt = select(Invoice).where(
        Invoice.document_id == uuid.UUID(document_id),
    ).options(selectinload(Invoice.line_items))
    result = await db.execute(stmt)
    return result.scalars().first()


# --- Node functions ---


async def extract_node(state: VERIDIANState) -> dict:
    """Call ExtractionService and populate extraction_result + confidence."""
    log = logger.bind(document_id=state["document_id"])
    log.info("extract_node_start")

    service = _get_extraction_service()
    result = service.extract(
        document_type=state["document_type"],
        s3_bucket=state["s3_bucket"],
        s3_key=state["s3_key"],
    )

    confidence = result.pop("confidence_scores", {})

    log.info("extract_node_complete", fields=len(result))
    return {
        "extraction_result": result,
        "extraction_confidence": confidence,
        "extraction_attempts": state.get("extraction_attempts", 0) + 1,
    }


async def confidence_check_node(state: VERIDIANState) -> dict:
    """Flag fields with confidence < 0.7 and set requires_hitl if any found."""
    confidence = state.get("extraction_confidence") or {}
    low_fields = [
        f"{field} ({score:.2f})"
        for field, score in confidence.items()
        if score < 0.7
    ]

    if low_fields:
        reason = f"Low confidence fields: {', '.join(low_fields)}"
        logger.info("confidence_check_hitl", fields=low_fields)
        return {"requires_hitl": True, "hitl_reason": reason}

    logger.info("confidence_check_passed")
    return {"requires_hitl": False, "hitl_reason": None}


async def validate_node(state: VERIDIANState) -> dict:
    """Run deterministic validation rules on extraction result."""
    from veridian.services.validation import ValidationService

    document_type = state["document_type"]
    extraction_result = state["extraction_result"]

    result = ValidationService.validate(document_type, extraction_result)

    logger.info(
        "validate_node_complete",
        passed=result.passed,
        error_count=len(result.errors),
    )
    return {
        "validation_passed": result.passed,
        "validation_errors": result.errors,
    }


async def store_node(state: VERIDIANState) -> dict:
    """Persist extraction results to the appropriate table."""
    document_type = state["document_type"]
    extraction = state["extraction_result"]
    doc_id = uuid.UUID(state["document_id"])
    confidence = state.get("extraction_confidence")
    validation_passed = state.get("validation_passed", False)
    validation_errors = state.get("validation_errors")

    db = _get_db_session()

    if document_type == "tally_sheet":
        await _store_tally_sheet(db, doc_id, extraction, confidence, validation_passed, validation_errors)
    elif document_type == "invoice":
        await _store_invoice(db, doc_id, extraction, confidence, validation_passed, validation_errors)
    elif document_type == "delivery_slip":
        await _store_delivery_slip(db, doc_id, extraction, confidence, validation_passed, validation_errors)

    logger.info("store_node_complete", document_type=document_type)
    return {}


async def match_node(state: VERIDIANState) -> dict:
    """Run 3-way matching for invoices."""
    log = logger.bind(document_id=state["document_id"])
    log.info("match_node_start")

    invoice = await _get_invoice_for_match(state["document_id"])
    if not invoice:
        log.warning("match_node_no_invoice")
        return {"match_status": "no_match", "match_details": None}

    db = _get_db_session()
    service = _get_matching_service()
    result = await service.match(invoice, db)

    match_details = {
        "weight_comparison": result.weight_comparison,
        "matched_tally_ids": [str(tid) for tid in result.matched_tally_ids],
        "discrepancies": result.discrepancies,
    }

    log.info("match_node_complete", status=result.status)
    return {
        "match_status": result.status,
        "match_details": match_details,
    }


async def finalize_node(state: VERIDIANState) -> dict:
    """Mark pipeline as completed."""
    return {"pipeline_status": "completed"}


# --- Storage helpers ---


def _parse_date(date_str: str | None) -> date_type | None:
    if not date_str:
        return None
    try:
        return date_type.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None


async def _store_tally_sheet(db, doc_id, extraction, confidence, passed, errors):
    from veridian.models.tally_sheet import TallySheet

    tally = TallySheet(
        document_id=doc_id,
        date=_parse_date(extraction.get("date")),
        supplier_name_raw=extraction.get("supplier_name"),
        material_type_raw=extraction.get("material_type"),
        material_form_raw=extraction.get("material_form"),
        gross_weight_kg=_to_decimal(extraction.get("gross_weight_kg")),
        tare_weight_kg=_to_decimal(extraction.get("tare_weight_kg")),
        net_weight_kg=_to_decimal(extraction.get("net_weight_kg")),
        vehicle_number=extraction.get("vehicle_number"),
        notes=extraction.get("notes"),
        extraction_confidence=confidence,
        validation_status="passed" if passed else "failed",
        validation_errors=errors,
    )
    db.add(tally)
    await db.flush()


async def _store_invoice(db, doc_id, extraction, confidence, passed, errors):
    from veridian.models.invoice import Invoice, InvoiceLineItem

    inv = Invoice(
        document_id=doc_id,
        invoice_number=extraction.get("invoice_number"),
        invoice_date=_parse_date(extraction.get("invoice_date")),
        billing_period_start=_parse_date(extraction.get("billing_period_start")),
        billing_period_end=_parse_date(extraction.get("billing_period_end")),
        supplier_name_raw=extraction.get("supplier_name"),
        subtotal_jpy=_to_decimal(extraction.get("subtotal_jpy")),
        tax_rate=_to_decimal(extraction.get("tax_rate")),
        tax_amount_jpy=_to_decimal(extraction.get("tax_amount_jpy")),
        total_jpy=_to_decimal(extraction.get("total_jpy")),
        extraction_confidence=confidence,
        validation_status="passed" if passed else "failed",
        validation_errors=errors,
        match_status="pending",
    )
    db.add(inv)
    await db.flush()

    for i, item in enumerate(extraction.get("line_items", [])):
        li = InvoiceLineItem(
            invoice_id=inv.id,
            line_number=i + 1,
            material_type_raw=item.get("material_type"),
            material_form_raw=item.get("material_form"),
            quantity_kg=_to_decimal(item.get("quantity_kg")),
            unit_price_jpy=_to_decimal(item.get("unit_price_jpy")),
            amount_jpy=_to_decimal(item.get("amount_jpy")),
        )
        db.add(li)
    await db.flush()


async def _store_delivery_slip(db, doc_id, extraction, confidence, passed, errors):
    from veridian.models.delivery_slip import DeliverySlip

    slip = DeliverySlip(
        document_id=doc_id,
        delivery_slip_number=extraction.get("delivery_slip_number"),
        delivery_date=_parse_date(extraction.get("delivery_date")),
        supplier_name_raw=extraction.get("supplier_name"),
        material_type_raw=extraction.get("material_type"),
        material_form_raw=extraction.get("material_form"),
        delivered_weight_kg=_to_decimal(extraction.get("delivered_weight_kg")),
        notes=extraction.get("notes"),
        extraction_confidence=confidence,
        validation_status="passed" if passed else "failed",
        validation_errors=errors,
    )
    db.add(slip)
    await db.flush()


def _to_decimal(value) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))
