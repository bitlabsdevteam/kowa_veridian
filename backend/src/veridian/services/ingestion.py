"""Ingestion service — orchestrates quality check, classification, and queue routing.

Processes SQS messages from the ingestion queue:
  Step 1: Download image from S3
  Step 2: Image quality assessment
  Step 3: Document classification
  Step 4: Enqueue to processing queue
Updates document status at each step per TDD 6.4.
"""
import json
import uuid
from datetime import UTC, datetime

import structlog

from veridian.models.document import Document
from veridian.services.classification import ClassificationService, classify_document
from veridian.services.image_quality import assess_image_quality

logger = structlog.get_logger()


class IngestionService:
    def __init__(
        self,
        db_session,
        s3_client,
        sqs_client,
        processing_queue_url: str,
        classification_service: ClassificationService | None = None,
    ) -> None:
        self.db = db_session
        self.s3 = s3_client
        self.sqs = sqs_client
        self.processing_queue_url = processing_queue_url
        self.classification_service = classification_service

    async def process_message(self, sqs_message: dict) -> None:
        """Process a single SQS ingestion message end-to-end."""
        body = json.loads(sqs_message["Body"])
        doc_id = uuid.UUID(body["document_id"])
        s3_bucket = body["s3_bucket"]
        s3_key = body["s3_key"]

        log = logger.bind(document_id=str(doc_id))
        log.info("ingestion_started")

        # Fetch document record
        doc = await self.db.get(Document, doc_id)
        if not doc:
            raise ValueError(f"Document {doc_id} not found in database")

        try:
            # Step 1: Download from S3
            await self._update_status(doc, "quality_check", "Downloading and checking image quality")
            image_bytes = self._download_from_s3(s3_bucket, s3_key)
            log.info("s3_download_complete", size=len(image_bytes))

            # Step 2: Image quality assessment
            quality_result = assess_image_quality(image_bytes)
            doc.image_quality_score = quality_result.overall_score
            doc.image_quality_details = quality_result.details
            doc.quality_check_passed = quality_result.passed

            if not quality_result.passed:
                await self._update_status(
                    doc, "rejected",
                    f"Quality check failed: {'; '.join(quality_result.rejection_reasons)}",
                )
                log.warning("quality_check_failed", reasons=quality_result.rejection_reasons)
                return

            log.info("quality_check_passed", score=quality_result.overall_score)

            # Step 3: Classification
            await self._update_status(doc, "classifying", "Classifying document type")
            filename = doc.original_filename or s3_key.split("/")[-1]
            classification = classify_document(
                image_bytes=image_bytes,
                filename=filename,
                ai_enabled=False,  # Stub mode for v1
            )
            doc.document_type = classification.document_type
            log.info(
                "classification_complete",
                document_type=classification.document_type,
                confidence=classification.confidence,
            )

            # Step 4: Enqueue to processing queue
            await self._update_status(doc, "classified", "Queued for extraction processing")
            sqs_response = self.sqs.send_message(
                QueueUrl=self.processing_queue_url,
                MessageBody=json.dumps({
                    "document_id": str(doc_id),
                    "s3_bucket": s3_bucket,
                    "s3_key": s3_key,
                    "document_type": classification.document_type,
                    "mime_type": body.get("mime_type", ""),
                }),
            )
            doc.processing_queue_message_id = sqs_response.get("MessageId")
            log.info("enqueued_for_processing", message_id=sqs_response.get("MessageId"))

        except Exception:
            await self._update_status(doc, "failed", "Ingestion processing failed")
            log.exception("ingestion_failed")
            raise

    def _download_from_s3(self, bucket: str, key: str) -> bytes:
        """Download object from S3 and return raw bytes."""
        response = self.s3.get_object(Bucket=bucket, Key=key)
        return response["Body"].read()

    async def _update_status(self, doc: Document, status: str, message: str) -> None:
        """Update document status and persist."""
        doc.status = status
        doc.status_message = message
        doc.status_updated_at = datetime.now(UTC)
        await self.db.flush()
