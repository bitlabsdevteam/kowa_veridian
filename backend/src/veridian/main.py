"""FastAPI application entry point."""
import contextlib
from collections.abc import AsyncIterator
from pathlib import Path

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from veridian.api.router import api_router
from veridian.config import Settings
from veridian.core.database import close_db, init_db
from veridian.core.exceptions import register_exception_handlers
from veridian.core.logging import setup_logging

STATIC_DIR = Path(__file__).parent / "static"

logger = structlog.get_logger()


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application startup and shutdown."""
    settings = Settings()
    setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)
    init_db(settings.DATABASE_URL)
    logger.info("veridian_started", version="0.1.0")

    # Create LocalStack resources on startup if endpoint is configured
    if settings.AWS_ENDPOINT_URL:
        await _ensure_localstack_resources(settings)

    yield

    await close_db()
    logger.info("veridian_shutdown")


async def _ensure_localstack_resources(settings: Settings) -> None:
    """Create S3 buckets and SQS queues in LocalStack if they don't exist."""
    import boto3

    s3 = boto3.client(
        "s3",
        region_name=settings.AWS_REGION,
        endpoint_url=settings.AWS_ENDPOINT_URL,
    )
    cors_config = {
        "CORSRules": [
            {
                "AllowedHeaders": ["*"],
                "AllowedMethods": ["GET", "PUT", "POST", "HEAD"],
                "AllowedOrigins": ["*"],
                "ExposeHeaders": ["ETag"],
                "MaxAgeSeconds": 3600,
            }
        ]
    }

    for bucket in [settings.RAW_BUCKET, settings.PROCESSED_BUCKET]:
        try:
            s3.head_bucket(Bucket=bucket)
        except Exception:
            s3.create_bucket(
                Bucket=bucket,
                CreateBucketConfiguration={"LocationConstraint": settings.AWS_REGION},
            )
            logger.info("created_s3_bucket", bucket=bucket)
        s3.put_bucket_cors(Bucket=bucket, CORSConfiguration=cors_config)
        logger.info("configured_s3_cors", bucket=bucket)

    sqs = boto3.client(
        "sqs",
        region_name=settings.AWS_REGION,
        endpoint_url=settings.AWS_ENDPOINT_URL,
    )
    for queue_name in [
        "veridian-ingestion-queue",
        "veridian-processing-queue",
        "veridian-ingestion-dlq",
        "veridian-processing-dlq",
    ]:
        try:
            sqs.get_queue_url(QueueName=queue_name)
        except Exception:
            sqs.create_queue(QueueName=queue_name)
            logger.info("created_sqs_queue", queue=queue_name)


app = FastAPI(
    title="VERIDIAN API",
    description="AI Document Processing Pipeline for Kowa Tsusho",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS - permissive for local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router)

# Mount static files and serve index.html at root
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


@app.get("/")
async def root() -> FileResponse:
    """Serve the upload page at root."""
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html")
