"""Ingestion worker entrypoint — polls SQS ingestion queue.

Runs as a long-lived process (ECS task or local Docker container).
"""
import asyncio

import structlog

from veridian.config import Settings
from veridian.core.aws import create_s3_client, create_sqs_client
from veridian.core.database import async_session, init_db
from veridian.core.logging import setup_logging
from veridian.core.sqs_consumer import SQSConsumer
from veridian.services.ingestion import IngestionService

logger = structlog.get_logger()


async def _handle_message(settings: Settings, sqs_message: dict) -> None:
    """Create a fresh DB session per message and delegate to IngestionService."""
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


def main() -> None:
    settings = Settings()
    setup_logging(service_name="veridian-ingestion-worker", log_level=settings.LOG_LEVEL)
    init_db(settings.DATABASE_URL)

    logger.info("ingestion_worker_starting", queue_url=settings.INGESTION_QUEUE_URL)

    sqs = create_sqs_client(
        region=settings.AWS_REGION,
        endpoint_url=settings.AWS_ENDPOINT_URL,
    )

    async def handler(msg: dict) -> None:
        await _handle_message(settings, msg)

    consumer = SQSConsumer(
        sqs_client=sqs,
        queue_url=settings.INGESTION_QUEUE_URL,
        handler=handler,
        visibility_timeout=120,
    )

    asyncio.run(consumer.run())


if __name__ == "__main__":
    main()
