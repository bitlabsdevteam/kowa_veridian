"""Application settings via Pydantic BaseSettings."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # AWS
    AWS_REGION: str = "ap-northeast-1"
    AWS_ENDPOINT_URL: str | None = None  # LocalStack override
    AWS_S3_PUBLIC_ENDPOINT: str | None = None  # Browser-accessible S3 endpoint (e.g. http://localhost:4566)

    # S3 Buckets
    RAW_BUCKET: str = "veridian-raw-documents-dev"
    PROCESSED_BUCKET: str = "veridian-processed-dev"

    # SQS Queues
    INGESTION_QUEUE_URL: str = "http://localhost:4566/000000000000/veridian-ingestion-queue"
    PROCESSING_QUEUE_URL: str = "http://localhost:4566/000000000000/veridian-processing-queue"

    # AI Extraction — multi-model provider chain
    AI_ENABLED: bool = False
    AI_OPENAI_API_KEY: str = ""
    AI_OPENAI_MODEL: str = "gpt-4o"
    AI_ANTHROPIC_API_KEY: str = ""
    AI_ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"
    AI_OPENROUTER_API_KEY: str = ""
    AI_OPENROUTER_MODEL: str = "google/gemma-3-27b-it"
    AI_LOCALHOST_URL: str = "http://localhost:11434/v1"  # Ollama
    AI_LOCALHOST_MODEL: str = "gemma4"
    AI_FALLBACK_ORDER: str = "openai,anthropic,openrouter,localhost"  # comma-separated

    # Auth
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    # Logging
    LOG_LEVEL: str = "INFO"
    SERVICE_NAME: str = "veridian-api"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}
