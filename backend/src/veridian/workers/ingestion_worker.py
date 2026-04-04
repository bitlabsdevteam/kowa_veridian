"""Ingestion worker entrypoint — placeholder for Task 4."""
import time

import structlog

logger = structlog.get_logger()


def main() -> None:
    logger.info("ingestion_worker_started", status="waiting_for_implementation")
    while True:
        time.sleep(30)


if __name__ == "__main__":
    main()
