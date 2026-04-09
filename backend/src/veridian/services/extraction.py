"""AI extraction service per TDD Section 8.

Downloads image from S3, selects prompt by document_type, calls AI provider
(OpenAI primary, Anthropic / OpenRouter / localhost fallbacks) or returns stub data,
parses JSON, retries up to 3x with exponential backoff.

All providers use a consistent interface:
  - system prompt with JSON schema
  - base64 image + user instruction
  - temperature 0.0, max 4096 tokens
  - response parsed via _strip_and_parse_json
"""
import base64
import copy
import json
import time

import anthropic
import openai
import structlog

from veridian.prompts.delivery_slip import OUTPUT_SCHEMA as DS_SCHEMA
from veridian.prompts.delivery_slip import SYSTEM_PROMPT as DS_PROMPT
from veridian.prompts.invoice import OUTPUT_SCHEMA as INV_SCHEMA
from veridian.prompts.invoice import SYSTEM_PROMPT as INV_PROMPT
from veridian.prompts.tally_sheet import OUTPUT_SCHEMA as TS_SCHEMA
from veridian.prompts.tally_sheet import SYSTEM_PROMPT as TS_PROMPT
from veridian.services.extraction_stubs import STUBS

logger = structlog.get_logger()

_PROMPTS: dict[str, tuple[str, dict]] = {
    "tally_sheet": (TS_PROMPT, TS_SCHEMA),
    "invoice": (INV_PROMPT, INV_SCHEMA),
    "delivery_slip": (DS_PROMPT, DS_SCHEMA),
}

MAX_RETRIES = 3
BACKOFF_SECONDS = [1, 2, 4]

USER_INSTRUCTION = "Extract all fields from this document image. Return only valid JSON."


class ExtractionService:
    def __init__(
        self,
        s3_client,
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
        self.s3 = s3_client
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

    def extract(self, document_type: str, s3_bucket: str, s3_key: str) -> dict:
        """Extract structured JSON from a document image.

        Returns dict matching the document type's schema with per-field confidence scores.
        """
        if document_type not in _PROMPTS:
            raise ValueError(f"Unknown document type: {document_type}")

        if not self.ai_enabled:
            return self._extract_stub(document_type)

        image_bytes = self._download_from_s3(s3_bucket, s3_key)
        return self._extract_with_fallback(document_type, image_bytes)

    def _extract_stub(self, document_type: str) -> dict:
        """Return mock extraction data (deep copy to avoid shared state)."""
        logger.info("extraction_stub_mode", document_type=document_type)
        return copy.deepcopy(STUBS[document_type])

    def _extract_with_fallback(self, document_type: str, image_bytes: bytes) -> dict:
        """Try each provider in fallback order until one succeeds."""
        last_error = None
        for provider in self.fallback_order:
            try:
                logger.info("extraction_attempting_provider", provider=provider)
                result = self._call_provider(provider, document_type, image_bytes)
                logger.info("extraction_provider_success", provider=provider, document_type=document_type)
                return result
            except Exception as e:
                last_error = e
                logger.warning(
                    "extraction_provider_failed",
                    provider=provider,
                    error=str(e),
                )
        raise RuntimeError(f"All AI providers failed. Last error: {last_error}") from last_error

    def _call_provider(self, provider: str, document_type: str, image_bytes: bytes) -> dict:
        """Dispatch to the appropriate provider with retry logic."""
        dispatch = {
            "openai": self._extract_with_openai,
            "anthropic": self._extract_with_anthropic,
            "openrouter": self._extract_with_openrouter,
            "localhost": self._extract_with_localhost,
        }
        if provider not in dispatch:
            raise ValueError(f"Unknown AI provider: {provider}")
        return dispatch[provider](document_type, image_bytes)

    # -- Shared helpers for consistent request building -----------------------

    @staticmethod
    def _build_system_prompt(document_type: str) -> str:
        """Build the full system prompt with JSON schema for a document type."""
        system_prompt, output_schema = _PROMPTS[document_type]
        return f"{system_prompt}\n\n```json\n{json.dumps(output_schema, indent=2)}\n```"

    @staticmethod
    def _build_openai_messages(full_prompt: str, image_b64: str) -> list[dict]:
        """Build OpenAI-compatible messages array (used by OpenAI, OpenRouter, localhost)."""
        return [
            {"role": "system", "content": full_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                    },
                    {"type": "text", "text": USER_INSTRUCTION},
                ],
            },
        ]

    @staticmethod
    def _build_anthropic_messages(image_b64: str) -> list[dict]:
        """Build Anthropic-format messages array."""
        return [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": image_b64,
                        },
                    },
                    {"type": "text", "text": USER_INSTRUCTION},
                ],
            }
        ]

    # -- Provider implementations ---------------------------------------------

    def _extract_with_openai(self, document_type: str, image_bytes: bytes) -> dict:
        """Call OpenAI GPT-4o with vision for extraction."""
        full_prompt = self._build_system_prompt(document_type)
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = self._build_openai_messages(full_prompt, image_b64)

        client = openai.OpenAI(api_key=self.openai_api_key)

        return self._retry_extraction(
            provider_name="openai",
            document_type=document_type,
            call_fn=lambda: client.chat.completions.create(
                model=self.openai_model,
                temperature=0.0,
                max_tokens=4096,
                messages=messages,
            ),
            parse_fn=self._parse_openai_response,
        )

    def _extract_with_anthropic(self, document_type: str, image_bytes: bytes) -> dict:
        """Call Anthropic Claude directly via API."""
        full_prompt = self._build_system_prompt(document_type)
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = self._build_anthropic_messages(image_b64)

        client = anthropic.Anthropic(api_key=self.anthropic_api_key)

        return self._retry_extraction(
            provider_name="anthropic",
            document_type=document_type,
            call_fn=lambda: client.messages.create(
                model=self.anthropic_model,
                max_tokens=4096,
                temperature=0.0,
                system=full_prompt,
                messages=messages,
            ),
            parse_fn=self._parse_anthropic_response,
        )

    def _extract_with_openrouter(self, document_type: str, image_bytes: bytes) -> dict:
        """Call OpenRouter API (OpenAI-compatible endpoint)."""
        full_prompt = self._build_system_prompt(document_type)
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = self._build_openai_messages(full_prompt, image_b64)

        client = openai.OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.openrouter_api_key,
        )

        return self._retry_extraction(
            provider_name="openrouter",
            document_type=document_type,
            call_fn=lambda: client.chat.completions.create(
                model=self.openrouter_model,
                temperature=0.0,
                max_tokens=4096,
                messages=messages,
            ),
            parse_fn=self._parse_openai_response,
        )

    def _extract_with_localhost(self, document_type: str, image_bytes: bytes) -> dict:
        """Call localhost Ollama (OpenAI-compatible endpoint)."""
        full_prompt = self._build_system_prompt(document_type)
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        messages = self._build_openai_messages(full_prompt, image_b64)

        client = openai.OpenAI(base_url=self.localhost_url, api_key="not-needed")

        return self._retry_extraction(
            provider_name="localhost",
            document_type=document_type,
            call_fn=lambda: client.chat.completions.create(
                model=self.localhost_model,
                temperature=0.0,
                max_tokens=4096,
                messages=messages,
            ),
            parse_fn=self._parse_openai_response,
        )

    # -- Retry + response parsing ---------------------------------------------

    def _retry_extraction(self, provider_name: str, document_type: str, call_fn, parse_fn) -> dict:
        """Retry logic with exponential backoff."""
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                response = call_fn()
                result = parse_fn(response)
                logger.info(
                    "ai_extraction_complete",
                    provider=provider_name,
                    document_type=document_type,
                    attempt=attempt + 1,
                )
                return result
            except Exception as e:
                last_error = e
                logger.warning(
                    "ai_extraction_retry",
                    provider=provider_name,
                    document_type=document_type,
                    attempt=attempt + 1,
                    error=str(e),
                )
                if attempt < MAX_RETRIES - 1:
                    time.sleep(BACKOFF_SECONDS[attempt])
        raise last_error  # type: ignore[misc]

    @staticmethod
    def _parse_openai_response(response) -> dict:
        """Parse OpenAI-compatible chat completion response (OpenAI, OpenRouter, localhost)."""
        text_content = response.choices[0].message.content.strip()
        return ExtractionService._strip_and_parse_json(text_content)

    @staticmethod
    def _parse_anthropic_response(response) -> dict:
        """Parse Anthropic messages response."""
        text_content = response.content[0].text.strip()
        return ExtractionService._strip_and_parse_json(text_content)

    @staticmethod
    def _strip_and_parse_json(text: str) -> dict:
        """Strip markdown fences if present and parse JSON."""
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
        return json.loads(text)

    def _download_from_s3(self, bucket: str, key: str) -> bytes:
        """Download object from S3."""
        response = self.s3.get_object(Bucket=bucket, Key=key)
        return response["Body"].read()
