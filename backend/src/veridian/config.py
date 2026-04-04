"""Application settings via Pydantic BaseSettings."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # AWS
    AWS_REGION: str = "ap-northeast-1"
    AWS_ENDPOINT_URL: str | None = None  # LocalStack override

    # S3 Buckets
    RAW_BUCKET: str = "veridian-raw-documents-dev"
    PROCESSED_BUCKET: str = "veridian-processed-dev"

    # SQS Queues
    INGESTION_QUEUE_URL: str = "http://localhost:4566/000000000000/veridian-ingestion-queue"
    PROCESSING_QUEUE_URL: str = "http://localhost:4566/000000000000/veridian-processing-queue"

    # Bedrock
    BEDROCK_ENABLED: bool = False
    BEDROCK_MODEL_ID: str = "anthropic.claude-sonnet-4-20250514"

    # Auth
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    # Logging
    LOG_LEVEL: str = "INFO"
    SERVICE_NAME: str = "veridian-api"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}
