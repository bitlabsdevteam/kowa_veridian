"""Orchestrator worker entrypoint — polls SQS processing queue.

Invokes the LangGraph pipeline per message, updates document status
at completion.
"""
import asyncio
import json
import uuid
from datetime import UTC, datetime

import structlog

from veridian.config import Settings
from veridian.core.aws import create_s3_client, create_sqs_client
from veridian.core.database import async_session, init_db
from veridian.core.logging import setup_logging
from veridian.core.sqs_consumer import SQSConsumer
from veridian.models.document import Document
from veridian.orchestrator import nodes as orchestrator_nodes
from veridian.orchestrator.graph import build_graph
from veridian.services.extraction import ExtractionService

logger = structlog.get_logger()


async def _handle_message(settings: Settings, sqs_message: dict) -> None:
    """Process one SQS message through the LangGraph pipeline."""
    body = json.loads(sqs_message["Body"])
    doc_id = uuid.UUID(body["document_id"])
    log = logger.bind(document_id=str(doc_id))

    async with async_session() as session:
        # Update document status to extracting
        doc = await session.get(Document, doc_id)
        if not doc:
            log.error("document_not_found")
            return

        doc.status = "extracting"
        doc.status_message = "Running extraction pipeline"
        doc.status_updated_at = datetime.now(UTC)
        await session.flush()

        # Configure node dependencies
        s3 = create_s3_client(
            region=settings.AWS_REGION,
            endpoint_url=settings.AWS_ENDPOINT_URL,
        )
        fallback_order = [p.strip() for p in settings.AI_FALLBACK_ORDER.split(",")]
        orchestrator_nodes._extraction_service = ExtractionService(
            s3_client=s3,
            ai_enabled=settings.AI_ENABLED,
            fallback_order=fallback_order,
            openai_api_key=settings.AI_OPENAI_API_KEY,
            openai_model=settings.AI_OPENAI_MODEL,
            anthropic_api_key=settings.AI_ANTHROPIC_API_KEY,
            anthropic_model=settings.AI_ANTHROPIC_MODEL,
            openrouter_api_key=settings.AI_OPENROUTER_API_KEY,
            openrouter_model=settings.AI_OPENROUTER_MODEL,
            localhost_url=settings.AI_LOCALHOST_URL,
            localhost_model=settings.AI_LOCALHOST_MODEL,
        )
        orchestrator_nodes._db_session = session

        # Run the pipeline
        graph = build_graph()
        initial_state = {
            "document_id": str(doc_id),
            "s3_bucket": body["s3_bucket"],
            "s3_key": body["s3_key"],
            "document_type": body["document_type"],
            "extraction_result": None,
            "extraction_confidence": None,
            "extraction_attempts": 0,
            "validation_passed": None,
            "validation_errors": None,
            "match_status": None,
            "match_details": None,
            "requires_hitl": False,
            "hitl_reason": None,
            "pipeline_status": "running",
            "error": None,
        }

        try:
            final_state = await graph.ainvoke(initial_state)

            doc.status = "completed"
            doc.status_message = "Pipeline completed successfully"
            doc.status_updated_at = datetime.now(UTC)
            log.info("pipeline_completed", match_status=final_state.get("match_status"))
        except Exception:
            doc.status = "failed"
            doc.status_message = "Pipeline failed"
            doc.status_updated_at = datetime.now(UTC)
            log.exception("pipeline_failed")
            raise
        finally:
            await session.commit()
            orchestrator_nodes._extraction_service = None
            orchestrator_nodes._db_session = None


def main() -> None:
    settings = Settings()
    setup_logging(service_name="veridian-orchestrator-worker", log_level=settings.LOG_LEVEL)
    init_db(settings.DATABASE_URL)

    logger.info("orchestrator_worker_starting", queue_url=settings.PROCESSING_QUEUE_URL)

    sqs = create_sqs_client(
        region=settings.AWS_REGION,
        endpoint_url=settings.AWS_ENDPOINT_URL,
    )

    async def handler(msg: dict) -> None:
        await _handle_message(settings, msg)

    consumer = SQSConsumer(
        sqs_client=sqs,
        queue_url=settings.PROCESSING_QUEUE_URL,
        handler=handler,
        visibility_timeout=300,
    )

    asyncio.run(consumer.run())


if __name__ == "__main__":
    main()
