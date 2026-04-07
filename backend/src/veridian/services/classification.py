"""Document classification service per TDD 6.4.

Stub mode: classifies by filename pattern.
Bedrock mode: calls Claude for visual classification (future).
"""
import re
from dataclasses import dataclass

import structlog

logger = structlog.get_logger()

# Filename patterns for stub classification
_TALLY_PATTERNS = [
    re.compile(r"tally", re.IGNORECASE),
    re.compile(r"入庫票"),
]
_INVOICE_PATTERNS = [
    re.compile(r"invoice", re.IGNORECASE),
    re.compile(r"請求書"),
]
_DELIVERY_PATTERNS = [
    re.compile(r"delivery", re.IGNORECASE),
    re.compile(r"納品書"),
]


@dataclass
class ClassificationResult:
    document_type: str  # tally_sheet | invoice | delivery_slip
    confidence: float
    method: str  # filename_stub | bedrock


def classify_document(
    image_bytes: bytes,
    filename: str,
    bedrock_enabled: bool = False,
) -> ClassificationResult:
    """Classify a document image into one of the three document types.

    When bedrock_enabled=False, uses filename-based heuristics.
    When bedrock_enabled=True, calls Bedrock with a lightweight classification prompt (future).
    """
    if bedrock_enabled:
        return _classify_with_bedrock(image_bytes, filename)
    return _classify_by_filename(filename)


def _classify_by_filename(filename: str) -> ClassificationResult:
    """Classify document type from filename patterns."""
    for pattern in _TALLY_PATTERNS:
        if pattern.search(filename):
            result = ClassificationResult(
                document_type="tally_sheet",
                confidence=0.8,
                method="filename_stub",
            )
            logger.info("document_classified", document_type=result.document_type, method=result.method)
            return result

    for pattern in _INVOICE_PATTERNS:
        if pattern.search(filename):
            result = ClassificationResult(
                document_type="invoice",
                confidence=0.8,
                method="filename_stub",
            )
            logger.info("document_classified", document_type=result.document_type, method=result.method)
            return result

    for pattern in _DELIVERY_PATTERNS:
        if pattern.search(filename):
            result = ClassificationResult(
                document_type="delivery_slip",
                confidence=0.8,
                method="filename_stub",
            )
            logger.info("document_classified", document_type=result.document_type, method=result.method)
            return result

    # Default to delivery_slip for unrecognized filenames
    result = ClassificationResult(
        document_type="delivery_slip",
        confidence=0.5,
        method="filename_stub",
    )
    logger.info("document_classified", document_type=result.document_type, method=result.method, fallback=True)
    return result


def _classify_with_bedrock(image_bytes: bytes, filename: str) -> ClassificationResult:
    """Classify using Bedrock Claude vision. Placeholder for future implementation."""
    # Fall back to filename classification for now
    logger.warning("bedrock_classification_not_implemented", fallback="filename_stub")
    return _classify_by_filename(filename)
