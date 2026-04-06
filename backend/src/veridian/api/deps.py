"""FastAPI dependencies for injection."""
from collections.abc import AsyncGenerator

import structlog
from fastapi import Header
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from veridian.config import Settings
from veridian.core.auth import decode_access_token
from veridian.core.aws import create_s3_client, create_sqs_client
from veridian.core.database import get_db as _get_db
from veridian.core.exceptions import VeridianError

logger = structlog.get_logger()

_settings: Settings | None = None


def _get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session."""
    async for session in _get_db():
        yield session


def get_s3_client():
    """Get an S3 client (LocalStack-aware)."""
    settings = _get_settings()
    return create_s3_client(
        region=settings.AWS_REGION,
        endpoint_url=settings.AWS_ENDPOINT_URL,
    )


def get_sqs_client():
    """Get an SQS client (LocalStack-aware)."""
    settings = _get_settings()
    return create_sqs_client(
        region=settings.AWS_REGION,
        endpoint_url=settings.AWS_ENDPOINT_URL,
    )


async def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    """Decode JWT and return user claims. V1: accepts any valid token."""
    if not authorization:
        raise VeridianError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Missing Authorization header",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise VeridianError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Invalid authorization scheme. Use: Bearer <token>",
        )

    try:
        payload = decode_access_token(token)
    except JWTError as e:
        raise VeridianError(
            status_code=401,
            code="UNAUTHORIZED",
            message=f"Invalid or expired token: {e}",
        ) from None

    return {
        "user_id": payload["sub"],
        "email": payload.get("email"),
        "role": payload.get("role"),
    }
