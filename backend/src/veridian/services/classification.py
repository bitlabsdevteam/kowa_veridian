"""Document classification service per TDD 6.4.

Stub mode: classifies by filename pattern.
AI mode: calls vision model with multi-model fallback chain for visual classification.
"""
import base64
import json
import re
import time
from dataclasses import dataclass

import anthropic
import openai
import structlog

from veridian.prompts.classification import SYSTEM_PROMPT as CLASSIFICATION_PROMPT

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

VALID_TYPES = {"tally_sheet", "invoice", "delivery_slip"}
MAX_RETRIES = 2
BACKOFF_SECONDS = [1, 2]
USER_INSTRUCTION = "Classify this document image. Return only valid JSON."


@dataclass
class ClassificationResult:
    document_type: str  # tally_sheet | invoice | delivery_slip
    confidence: float
    method: str  # filename_stub | ai_vision


class ClassificationService:
    """Multi-model AI document classifier with filename fallback."""

    def __init__(
        self,
        ai_enabled: bool = False,
        fallback_order: list[str] | None = None,
        openai_api_key: str = "",
        openai_model: str = "gpt-4o",
        anthropic_api_key: str = "",
        anthropic_model: str = "claude-sonnet-4-20250514",
        openrouter_api_key: str = "",
        openrouter_model: str = "google/gemma-3-27b-it",
        localhost_url: str = "http://localhost:11434/v1",
        localhost_model: str = "gemma4",
    ) -> None:
        self.ai_enabled = ai_enabled
        self.fallback_order = fallback_order or ["openai", "anthropic", "openrouter", "localhost"]
        self.openai_api_key = openai_api_key
        self.openai_model = openai_model
        self.anthropic_api_key = anthropic_api_key
        self.anthropic_model = anthropic_model
        self.openrouter_api_key = openrouter_api_key
        self.openrouter_model = openrouter_model
        self.localhost_url = localhost_url
        self.localhost_model = localhost_model

    def classify(self, image_bytes: bytes, filename: str) -> ClassificationResult:
        """Classify a document image into one of the three document types."""
        if not self.ai_enabled:
            return _classify_by_filename(filename)

        try:
            result = self._classify_with_ai(image_bytes)
            logger.info(
                "ai_classification_complete",
                document_type=result.document_type,
                confidence=result.confidence,
            )
            return result
        except Exception:
            logger.warning("ai_classification_failed_all_providers", fallback="filename_stub")
            return _classify_by_filename(filename)

    def _classify_with_ai(self, image_bytes: bytes) -> ClassificationResult:
        """Try each provider in fallback order until one succeeds."""
        last_error = None
        for provider in self.fallback_order:
            try:
                logger.info("classification_attempting_provider", provider=provider)
                result = self._call_provider(provider, image_bytes)
                logger.info("classification_provider_success", provider=provider)
                return result
            except Exception as e:
                last_error = e
                logger.warning(
                    "classification_provider_failed",
                    provider=provider,
                    error=str(e),
                )
        raise RuntimeError(f"All AI providers failed for classification. Last error: {last_error}") from last_error

    def _call_provider(self, provider: str, image_bytes: bytes) -> ClassificationResult:
        """Dispatch to the appropriate provider with retry logic."""
        dispatch = {
            "openai": self._classify_with_openai,
            "anthropic": self._classify_with_anthropic,
            "openrouter": self._classify_with_openrouter,
            "localhost": self._classify_with_localhost,
        }
        if provider not in dispatch:
            raise ValueError(f"Unknown AI provider: {provider}")
        return dispatch[provider](image_bytes)

    # -- Provider implementations -------------------------------------------------

    def _classify_with_openai(self, image_bytes: bytes) -> ClassificationResult:
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = _build_openai_messages(image_b64)
        client = openai.OpenAI(api_key=self.openai_api_key)
        return self._retry_classification(
            provider_name="openai",
            call_fn=lambda: client.chat.completions.create(
                model=self.openai_model, temperature=0.0, max_tokens=256, messages=messages,
            ),
            parse_fn=_parse_openai_response,
        )

    def _classify_with_anthropic(self, image_bytes: bytes) -> ClassificationResult:
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = _build_anthropic_messages(image_b64)
        client = anthropic.Anthropic(api_key=self.anthropic_api_key)
        return self._retry_classification(
            provider_name="anthropic",
            call_fn=lambda: client.messages.create(
                model=self.anthropic_model, max_tokens=256, temperature=0.0,
                system=CLASSIFICATION_PROMPT, messages=messages,
            ),
            parse_fn=_parse_anthropic_response,
        )

    def _classify_with_openrouter(self, image_bytes: bytes) -> ClassificationResult:
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = _build_openai_messages(image_b64)
        client = openai.OpenAI(base_url="https://openrouter.ai/api/v1", api_key=self.openrouter_api_key)
        return self._retry_classification(
            provider_name="openrouter",
            call_fn=lambda: client.chat.completions.create(
                model=self.openrouter_model, temperature=0.0, max_tokens=256, messages=messages,
            ),
            parse_fn=_parse_openai_response,
        )

    def _classify_with_localhost(self, image_bytes: bytes) -> ClassificationResult:
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = _build_openai_messages(image_b64)
        client = openai.OpenAI(base_url=self.localhost_url, api_key="not-needed")
        return self._retry_classification(
            provider_name="localhost",
            call_fn=lambda: client.chat.completions.create(
                model=self.localhost_model, temperature=0.0, max_tokens=256, messages=messages,
            ),
            parse_fn=_parse_openai_response,
        )

    # -- Retry logic --------------------------------------------------------------

    def _retry_classification(self, provider_name: str, call_fn, parse_fn) -> ClassificationResult:
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                response = call_fn()
                result = parse_fn(response)
                logger.info("ai_classification_attempt_success", provider=provider_name, attempt=attempt + 1)
                return result
            except Exception as e:
                last_error = e
                logger.warning(
                    "ai_classification_retry", provider=provider_name, attempt=attempt + 1, error=str(e),
                )
                if attempt < MAX_RETRIES - 1:
                    time.sleep(BACKOFF_SECONDS[attempt])
        raise last_error  # type: ignore[misc]


# -- Message builders (module-level for reuse in tests) ---------------------------


def _build_openai_messages(image_b64: str) -> list[dict]:
    return [
        {"role": "system", "content": CLASSIFICATION_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                {"type": "text", "text": USER_INSTRUCTION},
            ],
        },
    ]


def _build_anthropic_messages(image_b64: str) -> list[dict]:
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/jpeg", "data": image_b64},
                },
                {"type": "text", "text": USER_INSTRUCTION},
            ],
        },
    ]


# -- Response parsers -------------------------------------------------------------


def _strip_and_parse_json(text: str) -> dict:
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
    return json.loads(text)


def _parse_classification_json(data: dict) -> ClassificationResult:
    """Validate and convert parsed JSON to ClassificationResult."""
    doc_type = data.get("document_type", "").strip()
    if doc_type not in VALID_TYPES:
        raise ValueError(f"Invalid document_type from AI: '{doc_type}'. Expected one of {VALID_TYPES}")
    confidence = float(data.get("confidence", 0.8))
    return ClassificationResult(document_type=doc_type, confidence=confidence, method="ai_vision")


def _parse_openai_response(response) -> ClassificationResult:
    text = response.choices[0].message.content.strip()
    data = _strip_and_parse_json(text)
    return _parse_classification_json(data)


def _parse_anthropic_response(response) -> ClassificationResult:
    text = response.content[0].text.strip()
    data = _strip_and_parse_json(text)
    return _parse_classification_json(data)


# -- Filename-based classification (stub/fallback) --------------------------------


def _classify_by_filename(filename: str) -> ClassificationResult:
    """Classify document type from filename patterns."""
    for pattern in _TALLY_PATTERNS:
        if pattern.search(filename):
            result = ClassificationResult(document_type="tally_sheet", confidence=0.8, method="filename_stub")
            logger.info("document_classified", document_type=result.document_type, method=result.method)
            return result

    for pattern in _INVOICE_PATTERNS:
        if pattern.search(filename):
            result = ClassificationResult(document_type="invoice", confidence=0.8, method="filename_stub")
            logger.info("document_classified", document_type=result.document_type, method=result.method)
            return result

    for pattern in _DELIVERY_PATTERNS:
        if pattern.search(filename):
            result = ClassificationResult(document_type="delivery_slip", confidence=0.8, method="filename_stub")
            logger.info("document_classified", document_type=result.document_type, method=result.method)
            return result

    result = ClassificationResult(document_type="delivery_slip", confidence=0.5, method="filename_stub")
    logger.info("document_classified", document_type=result.document_type, method=result.method, fallback=True)
    return result


# -- Legacy function interface (backwards-compatible) ------------------------------


def classify_document(
    image_bytes: bytes,
    filename: str,
    ai_enabled: bool = False,
) -> ClassificationResult:
    """Legacy function interface. Use ClassificationService for AI mode."""
    if ai_enabled:
        logger.warning("classify_document_legacy_ai_call", hint="Use ClassificationService for full AI support")
        return _classify_by_filename(filename)
    return _classify_by_filename(filename)
