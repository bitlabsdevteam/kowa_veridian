"""Lambda handler for SQS-triggered ingestion events.

Used in AWS deployment (Lambda receives SQS batches).
Local dev uses the worker entrypoint instead.
"""
import asyncio

import structlog

from veridian.config import Settings
from veridian.core.aws import create_s3_client, create_sqs_client
from veridian.core.database import async_session, init_db
from veridian.core.logging import setup_logging
from veridian.services.ingestion import IngestionService

logger = structlog.get_logger()

_initialized = False


def _ensure_initialized() -> Settings:
    """One-time cold-start initialization."""
    global _initialized
    settings = Settings()
    if not _initialized:
        setup_logging(service_name="veridian-ingestion-lambda", log_level=settings.LOG_LEVEL)
        init_db(settings.DATABASE_URL)
        _initialized = True
    return settings


async def _process_record(settings: Settings, record: dict) -> None:
    """Process a single SQS record from the Lambda event."""
    # Reshape Lambda SQS record to match the format SQSConsumer/IngestionService expects
    sqs_message = {
        "MessageId": record.get("messageId", ""),
        "ReceiptHandle": record.get("receiptHandle", ""),
        "Body": record.get("body", "{}"),
    }

    async with async_session() as session:
        service = IngestionService(
            db_session=session,
            s3_client=create_s3_client(
                region=settings.AWS_REGION,
                endpoint_url=settings.AWS_ENDPOINT_URL,
            ),
            sqs_client=create_sqs_client(
                region=settings.AWS_REGION,
                endpoint_url=settings.AWS_ENDPOINT_URL,
            ),
            processing_queue_url=settings.PROCESSING_QUEUE_URL,
        )
        await service.process_message(sqs_message)
        await session.commit()


def handler(event: dict, context) -> dict:
    """AWS Lambda handler for SQS ingestion trigger."""
    settings = _ensure_initialized()

    records = event.get("Records", [])
    logger.info("lambda_invoked", record_count=len(records))

    failures = []
    for record in records:
        try:
            asyncio.get_event_loop().run_until_complete(
                _process_record(settings, record)
            )
        except Exception:
            msg_id = record.get("messageId", "unknown")
            logger.exception("lambda_record_failed", message_id=msg_id)
            failures.append({"itemIdentifier": msg_id})

    # SQS partial batch failure reporting
    response: dict = {}
    if failures:
        response["batchItemFailures"] = failures

    return response
