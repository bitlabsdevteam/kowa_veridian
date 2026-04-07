"""SQS consumer base class with long-poll loop and graceful shutdown.

Used by ingestion and orchestrator workers.
"""
import asyncio
import signal
from collections.abc import Awaitable, Callable

import structlog

logger = structlog.get_logger()

MessageHandler = Callable[[dict], Awaitable[None]]


class SQSConsumer:
    """Polls an SQS queue, dispatches messages to a handler, deletes on success."""

    def __init__(
        self,
        sqs_client,
        queue_url: str,
        handler: MessageHandler,
        wait_time_seconds: int = 20,
        max_messages: int = 1,
        visibility_timeout: int = 120,
    ) -> None:
        self.sqs_client = sqs_client
        self.queue_url = queue_url
        self.handler = handler
        self.wait_time_seconds = wait_time_seconds
        self.max_messages = max_messages
        self.visibility_timeout = visibility_timeout
        self._running = False

    def stop(self) -> None:
        """Signal the consumer to stop after the current poll."""
        logger.info("sqs_consumer_stopping", queue_url=self.queue_url)
        self._running = False

    async def poll_once(self) -> int:
        """Poll the queue once and process any messages. Returns count of successfully processed messages."""
        response = self.sqs_client.receive_message(
            QueueUrl=self.queue_url,
            MaxNumberOfMessages=self.max_messages,
            WaitTimeSeconds=self.wait_time_seconds,
            VisibilityTimeout=self.visibility_timeout,
        )

        messages = response.get("Messages", [])
        if not messages:
            return 0

        processed = 0
        for msg in messages:
            msg_id = msg.get("MessageId", "unknown")
            try:
                await self.handler(msg)
                # Delete message on successful processing
                self.sqs_client.delete_message(
                    QueueUrl=self.queue_url,
                    ReceiptHandle=msg["ReceiptHandle"],
                )
                processed += 1
                logger.info("sqs_message_processed", message_id=msg_id)
            except Exception:
                # Don't delete — message returns to queue after visibility timeout
                logger.exception("sqs_message_failed", message_id=msg_id)

        return processed

    async def run(self) -> None:
        """Run the consumer loop until stopped. Register SIGTERM/SIGINT handlers."""
        self._running = True
        loop = asyncio.get_event_loop()

        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self.stop)

        logger.info("sqs_consumer_started", queue_url=self.queue_url)

        while self._running:
            try:
                await self.poll_once()
            except Exception:
                logger.exception("sqs_poll_error")
                # Brief backoff on unexpected errors
                await asyncio.sleep(5)

        logger.info("sqs_consumer_stopped", queue_url=self.queue_url)
