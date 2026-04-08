"""AI extraction service per TDD Section 8.

Downloads image from S3, selects prompt by document_type, calls Bedrock
(or returns stub data), parses JSON, retries up to 3x with exponential backoff.
"""
import copy
import json
import time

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


class ExtractionService:
    def __init__(
        self,
        s3_client,
        bedrock_enabled: bool = False,
        bedrock_client=None,
        bedrock_model_id: str = "anthropic.claude-sonnet-4-20250514",
    ) -> None:
        self.s3 = s3_client
        self.bedrock_enabled = bedrock_enabled
        self.bedrock = bedrock_client
        self.model_id = bedrock_model_id

    def extract(self, document_type: str, s3_bucket: str, s3_key: str) -> dict:
        """Extract structured JSON from a document image.

        Returns dict matching the document type's schema with per-field confidence scores.
        """
        if document_type not in _PROMPTS:
            raise ValueError(f"Unknown document type: {document_type}")

        if not self.bedrock_enabled:
            return self._extract_stub(document_type)

        image_bytes = self._download_from_s3(s3_bucket, s3_key)
        return self._extract_with_bedrock(document_type, image_bytes)

    def _extract_stub(self, document_type: str) -> dict:
        """Return mock extraction data (deep copy to avoid shared state)."""
        logger.info("extraction_stub_mode", document_type=document_type)
        return copy.deepcopy(STUBS[document_type])

    def _extract_with_bedrock(self, document_type: str, image_bytes: bytes) -> dict:
        """Call Bedrock Claude with document-type-specific prompt and retry logic."""
        system_prompt, output_schema = _PROMPTS[document_type]

        # Build the full prompt with schema
        full_prompt = f"{system_prompt}\n\n```json\n{json.dumps(output_schema, indent=2)}\n```"

        import base64
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")

        request_body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4096,
            "temperature": 0.0,
            "system": full_prompt,
            "messages": [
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
                        {
                            "type": "text",
                            "text": "Extract all fields from this document image. Return only valid JSON.",
                        },
                    ],
                }
            ],
        })

        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                response = self.bedrock.invoke_model(
                    modelId=self.model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=request_body,
                )

                response_body = json.loads(response["body"].read())
                text_content = response_body["content"][0]["text"]

                # Strip markdown fences if present
                text_content = text_content.strip()
                if text_content.startswith("```"):
                    text_content = text_content.split("\n", 1)[1]
                    if text_content.endswith("```"):
                        text_content = text_content[:-3]
                    text_content = text_content.strip()

                result = json.loads(text_content)
                logger.info(
                    "bedrock_extraction_complete",
                    document_type=document_type,
                    attempt=attempt + 1,
                )
                return result

            except Exception as e:
                last_error = e
                logger.warning(
                    "bedrock_extraction_retry",
                    document_type=document_type,
                    attempt=attempt + 1,
                    error=str(e),
                )
                if attempt < MAX_RETRIES - 1:
                    time.sleep(BACKOFF_SECONDS[attempt])

        raise last_error  # type: ignore[misc]

    def _download_from_s3(self, bucket: str, key: str) -> bytes:
        """Download object from S3."""
        response = self.s3.get_object(Bucket=bucket, Key=key)
        return response["Body"].read()
