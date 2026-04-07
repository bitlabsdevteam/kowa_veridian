"""Tests for ingestion service and SQS consumer — Task 4."""
import json
import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from veridian.models.document import Document


@pytest.fixture
def sample_document():
    doc_id = uuid.uuid4()
    return Document(
        id=doc_id,
        source="web_upload",
        s3_bucket="veridian-raw-documents-dev",
        s3_key=f"uploads/{doc_id}/tally_20260401.jpg",
        original_filename="tally_20260401.jpg",
        file_size_bytes=500_000,
        mime_type="image/jpeg",
        status="queued",
        uploader_user_id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
    )


@pytest.fixture
def sqs_message(sample_document):
    return {
        "MessageId": "test-msg-123",
        "ReceiptHandle": "receipt-handle-123",
        "Body": json.dumps({
            "document_id": str(sample_document.id),
            "s3_bucket": sample_document.s3_bucket,
            "s3_key": sample_document.s3_key,
            "mime_type": sample_document.mime_type,
            "source": sample_document.source,
        }),
    }


class TestIngestionServiceProcessMessage:
    @pytest.mark.asyncio
    async def test_successful_ingestion_updates_status_to_classified(self, sample_document, sqs_message):
        from veridian.services.ingestion import IngestionService

        mock_db = AsyncMock()
        mock_db.get = AsyncMock(return_value=sample_document)
        mock_s3 = MagicMock()
        # Return valid JPEG-like bytes that will pass quality (we'll mock quality check)
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image-bytes")),
        })
        mock_sqs = MagicMock()
        mock_sqs.send_message = MagicMock(return_value={"MessageId": "proc-msg-456"})

        service = IngestionService(
            db_session=mock_db,
            s3_client=mock_s3,
            sqs_client=mock_sqs,
            processing_queue_url="http://localhost:4566/000000000000/veridian-processing-queue",
        )

        with patch("veridian.services.ingestion.assess_image_quality") as mock_quality, \
             patch("veridian.services.ingestion.classify_document") as mock_classify:
            mock_quality.return_value = MagicMock(
                passed=True, overall_score=0.85, rejection_reasons=[], details={"resolution": "2048x1536"},
            )
            mock_classify.return_value = MagicMock(
                document_type="tally_sheet", confidence=0.9, method="filename_stub",
            )

            await service.process_message(sqs_message)

        assert sample_document.status == "classified"
        assert sample_document.document_type == "tally_sheet"
        assert sample_document.quality_check_passed is True
        mock_sqs.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_failed_quality_check_rejects_document(self, sample_document, sqs_message):
        from veridian.services.ingestion import IngestionService

        mock_db = AsyncMock()
        mock_db.get = AsyncMock(return_value=sample_document)
        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"bad-image")),
        })
        mock_sqs = MagicMock()

        service = IngestionService(
            db_session=mock_db,
            s3_client=mock_s3,
            sqs_client=mock_sqs,
            processing_queue_url="http://localhost:4566/000000000000/veridian-processing-queue",
        )

        with patch("veridian.services.ingestion.assess_image_quality") as mock_quality:
            mock_quality.return_value = MagicMock(
                passed=False, overall_score=0.2,
                rejection_reasons=["Resolution too low"],
                details={"resolution": "640x480"},
            )

            await service.process_message(sqs_message)

        assert sample_document.status == "rejected"
        assert sample_document.quality_check_passed is False
        # Should NOT enqueue to processing queue
        mock_sqs.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_document_not_found_raises(self, sqs_message):
        from veridian.services.ingestion import IngestionService

        mock_db = AsyncMock()
        mock_db.get = AsyncMock(return_value=None)
        mock_s3 = MagicMock()
        mock_sqs = MagicMock()

        service = IngestionService(
            db_session=mock_db,
            s3_client=mock_s3,
            sqs_client=mock_sqs,
            processing_queue_url="http://localhost:4566/000000000000/veridian-processing-queue",
        )

        with pytest.raises(ValueError, match="not found"):
            await service.process_message(sqs_message)

    @pytest.mark.asyncio
    async def test_s3_download_failure_sets_failed_status(self, sample_document, sqs_message):
        from veridian.services.ingestion import IngestionService

        mock_db = AsyncMock()
        mock_db.get = AsyncMock(return_value=sample_document)
        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(side_effect=Exception("S3 connection error"))
        mock_sqs = MagicMock()

        service = IngestionService(
            db_session=mock_db,
            s3_client=mock_s3,
            sqs_client=mock_sqs,
            processing_queue_url="http://localhost:4566/000000000000/veridian-processing-queue",
        )

        with pytest.raises(Exception, match="S3 connection error"):
            await service.process_message(sqs_message)

        assert sample_document.status == "failed"

    @pytest.mark.asyncio
    async def test_processing_queue_message_contains_document_type(self, sample_document, sqs_message):
        from veridian.services.ingestion import IngestionService

        mock_db = AsyncMock()
        mock_db.get = AsyncMock(return_value=sample_document)
        mock_s3 = MagicMock()
        mock_s3.get_object = MagicMock(return_value={
            "Body": MagicMock(read=MagicMock(return_value=b"fake-image")),
        })
        mock_sqs = MagicMock()
        mock_sqs.send_message = MagicMock(return_value={"MessageId": "proc-msg-789"})

        service = IngestionService(
            db_session=mock_db,
            s3_client=mock_s3,
            sqs_client=mock_sqs,
            processing_queue_url="http://localhost:4566/000000000000/veridian-processing-queue",
        )

        with patch("veridian.services.ingestion.assess_image_quality") as mock_quality, \
             patch("veridian.services.ingestion.classify_document") as mock_classify:
            mock_quality.return_value = MagicMock(
                passed=True, overall_score=0.85, rejection_reasons=[], details={},
            )
            mock_classify.return_value = MagicMock(
                document_type="invoice", confidence=0.9, method="filename_stub",
            )

            await service.process_message(sqs_message)

        call_args = mock_sqs.send_message.call_args
        body = json.loads(call_args[1]["MessageBody"] if "MessageBody" in call_args[1] else call_args.kwargs["MessageBody"])
        assert body["document_type"] == "invoice"
        assert body["document_id"] == str(sample_document.id)


class TestSQSConsumer:
    def test_consumer_instantiation(self):
        from veridian.core.sqs_consumer import SQSConsumer

        mock_sqs = MagicMock()
        consumer = SQSConsumer(
            sqs_client=mock_sqs,
            queue_url="http://localhost:4566/000000000000/veridian-ingestion-queue",
            handler=AsyncMock(),
        )
        assert consumer.queue_url == "http://localhost:4566/000000000000/veridian-ingestion-queue"
        assert consumer._running is False

    def test_consumer_stop_sets_running_false(self):
        from veridian.core.sqs_consumer import SQSConsumer

        mock_sqs = MagicMock()
        consumer = SQSConsumer(
            sqs_client=mock_sqs,
            queue_url="http://localhost:4566/000000000000/veridian-ingestion-queue",
            handler=AsyncMock(),
        )
        consumer._running = True
        consumer.stop()
        assert consumer._running is False

    @pytest.mark.asyncio
    async def test_consumer_poll_processes_messages(self):
        from veridian.core.sqs_consumer import SQSConsumer

        mock_sqs = MagicMock()
        msg = {"MessageId": "msg-1", "ReceiptHandle": "rh-1", "Body": '{"test": true}'}
        mock_sqs.receive_message = MagicMock(return_value={"Messages": [msg]})
        mock_sqs.delete_message = MagicMock()

        handler = AsyncMock()

        consumer = SQSConsumer(
            sqs_client=mock_sqs,
            queue_url="http://localhost:4566/000000000000/veridian-ingestion-queue",
            handler=handler,
        )

        # Poll once
        processed = await consumer.poll_once()

        assert processed == 1
        handler.assert_called_once_with(msg)
        mock_sqs.delete_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_consumer_poll_no_messages_returns_zero(self):
        from veridian.core.sqs_consumer import SQSConsumer

        mock_sqs = MagicMock()
        mock_sqs.receive_message = MagicMock(return_value={})

        consumer = SQSConsumer(
            sqs_client=mock_sqs,
            queue_url="http://localhost:4566/000000000000/veridian-ingestion-queue",
            handler=AsyncMock(),
        )

        processed = await consumer.poll_once()
        assert processed == 0

    @pytest.mark.asyncio
    async def test_consumer_does_not_delete_on_handler_failure(self):
        from veridian.core.sqs_consumer import SQSConsumer

        mock_sqs = MagicMock()
        msg = {"MessageId": "msg-1", "ReceiptHandle": "rh-1", "Body": '{"test": true}'}
        mock_sqs.receive_message = MagicMock(return_value={"Messages": [msg]})
        mock_sqs.delete_message = MagicMock()

        handler = AsyncMock(side_effect=Exception("processing failed"))

        consumer = SQSConsumer(
            sqs_client=mock_sqs,
            queue_url="http://localhost:4566/000000000000/veridian-ingestion-queue",
            handler=handler,
        )

        processed = await consumer.poll_once()

        assert processed == 0
        mock_sqs.delete_message.assert_not_called()
