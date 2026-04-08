"""LangGraph state schema per TDD Section 7.2."""
from typing import TypedDict


class VERIDIANState(TypedDict, total=False):
    # Input
    document_id: str
    s3_bucket: str
    s3_key: str

    # Classification (set by ingestion service)
    document_type: str | None

    # Extraction
    extraction_result: dict | None
    extraction_confidence: dict | None
    extraction_attempts: int

    # Validation
    validation_passed: bool | None
    validation_errors: list | None

    # Matching (invoices only)
    match_status: str | None
    match_details: dict | None

    # HITL
    requires_hitl: bool
    hitl_reason: str | None

    # Pipeline
    pipeline_status: str  # running | awaiting_hitl | completed | failed
    error: str | None
