"""Document upload API endpoints per TDD 5.2."""
import json
import math
import uuid
from datetime import UTC, datetime

import bcrypt
import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from veridian.api.deps import get_current_user, get_db, get_s3_client, get_sqs_client
from veridian.config import Settings
from veridian.core.auth import create_access_token
from veridian.core.exceptions import VeridianError
from veridian.models.document import Document
from veridian.models.user import User
from veridian.schemas.common import PaginatedResponse, PaginationMeta
from veridian.schemas.document import (
    ConfirmRequest,
    DocumentResponse,
    PresignRequest,
    PresignResponse,
    RegisterRequest,
    RegisterResponse,
    StatusResponse,
    TokenRequest,
    TokenResponse,
)

logger = structlog.get_logger()
router = APIRouter()

_settings: Settings | None = None


def _get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# --- Document Upload ---


@router.post("/documents/upload/presign", response_model=PresignResponse)
async def presign_upload(
    req: PresignRequest,
    db: AsyncSession = Depends(get_db),
    s3=Depends(get_s3_client),
    user: dict = Depends(get_current_user),
):
    """Generate a presigned S3 URL and create a document record with status 'uploaded'."""
    settings = _get_settings()
    doc_id = uuid.uuid4()
    s3_key = f"uploads/{doc_id}/{req.filename}"

    # Generate presigned PUT URL
    upload_url = s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.RAW_BUCKET,
            "Key": s3_key,
            "ContentType": req.content_type,
        },
        ExpiresIn=3600,
    )

    # Rewrite URL for browser access (Docker internal hostname -> localhost)
    if settings.AWS_S3_PUBLIC_ENDPOINT and settings.AWS_ENDPOINT_URL:
        upload_url = upload_url.replace(
            settings.AWS_ENDPOINT_URL, settings.AWS_S3_PUBLIC_ENDPOINT
        )

    # Create document record
    doc = Document(
        id=doc_id,
        source=req.source,
        s3_bucket=settings.RAW_BUCKET,
        s3_key=s3_key,
        original_filename=req.filename,
        file_size_bytes=req.file_size,
        mime_type=req.content_type,
        status="uploaded",
        uploader_user_id=uuid.UUID(user["user_id"]),
    )
    db.add(doc)

    logger.info("presign_generated", document_id=str(doc_id), filename=req.filename)

    return PresignResponse(
        document_id=str(doc_id),
        upload_url=upload_url,
        expires_in=3600,
    )


@router.post("/documents/upload/confirm", response_model=StatusResponse)
async def confirm_upload(
    req: ConfirmRequest,
    db: AsyncSession = Depends(get_db),
    s3=Depends(get_s3_client),
    sqs=Depends(get_sqs_client),
    user: dict = Depends(get_current_user),
):
    """Confirm S3 upload completed, transition to 'queued', send SQS message."""
    settings = _get_settings()
    doc_id = uuid.UUID(req.document_id)

    doc = await db.get(Document, doc_id)
    if not doc:
        raise VeridianError(
            status_code=404,
            code="NOT_FOUND",
            message=f"Document {req.document_id} not found",
        )

    if doc.status != "uploaded":
        raise VeridianError(
            status_code=409,
            code="INVALID_STATE",
            message=f"Document is in state '{doc.status}', expected 'uploaded'",
        )

    # Verify file exists in S3
    try:
        s3.head_object(Bucket=doc.s3_bucket, Key=doc.s3_key)
    except Exception:
        raise VeridianError(
            status_code=400,
            code="UPLOAD_NOT_FOUND",
            message="File not found in S3. Upload may not have completed.",
        ) from None

    # Send to ingestion queue
    sqs_response = sqs.send_message(
        QueueUrl=settings.INGESTION_QUEUE_URL,
        MessageBody=json.dumps({
            "document_id": str(doc_id),
            "s3_bucket": doc.s3_bucket,
            "s3_key": doc.s3_key,
            "mime_type": doc.mime_type,
            "source": doc.source,
        }),
    )

    # Update document status
    now = datetime.now(UTC)
    doc.status = "queued"
    doc.status_message = "Queued for ingestion processing"
    doc.status_updated_at = now
    doc.ingestion_queue_message_id = sqs_response.get("MessageId")

    logger.info("upload_confirmed", document_id=str(doc_id), sqs_message_id=sqs_response.get("MessageId"))

    return StatusResponse(
        document_id=str(doc_id),
        status=doc.status,
        status_message=doc.status_message,
        status_updated_at=doc.status_updated_at,
    )


# --- Document Status & Detail ---


@router.get("/documents/{document_id}/status", response_model=StatusResponse)
async def get_document_status(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """Lightweight status poll endpoint."""
    doc = await db.get(Document, uuid.UUID(document_id))
    if not doc:
        raise VeridianError(
            status_code=404,
            code="NOT_FOUND",
            message=f"Document {document_id} not found",
        )

    return StatusResponse(
        document_id=str(doc.id),
        status=doc.status,
        status_message=doc.status_message,
        status_updated_at=doc.status_updated_at,
    )


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """Get full document detail."""
    doc = await db.get(Document, uuid.UUID(document_id))
    if not doc:
        raise VeridianError(
            status_code=404,
            code="NOT_FOUND",
            message=f"Document {document_id} not found",
        )

    return DocumentResponse(
        id=str(doc.id),
        document_type=doc.document_type,
        source=doc.source,
        s3_bucket=doc.s3_bucket,
        s3_key=doc.s3_key,
        original_filename=doc.original_filename,
        file_size_bytes=doc.file_size_bytes,
        mime_type=doc.mime_type,
        status=doc.status,
        status_message=doc.status_message,
        status_updated_at=doc.status_updated_at,
        image_quality_score=float(doc.image_quality_score) if doc.image_quality_score is not None else None,
        quality_check_passed=doc.quality_check_passed,
        retry_count=doc.retry_count or 0,
        batch_id=str(doc.batch_id) if doc.batch_id else None,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


@router.get("/documents", response_model=PaginatedResponse[DocumentResponse])
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    document_type: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """List documents with pagination and filtering."""
    # Count query
    count_stmt = select(func.count(Document.id))
    if status:
        count_stmt = count_stmt.where(Document.status == status)
    if document_type:
        count_stmt = count_stmt.where(Document.document_type == document_type)

    count_result = await db.execute(count_stmt)
    total_items = count_result.scalar() or 0

    # Data query
    data_stmt = select(Document).order_by(Document.created_at.desc())
    if status:
        data_stmt = data_stmt.where(Document.status == status)
    if document_type:
        data_stmt = data_stmt.where(Document.document_type == document_type)
    data_stmt = data_stmt.offset((page - 1) * page_size).limit(page_size)

    data_result = await db.execute(data_stmt)
    docs = data_result.scalars().all()

    return PaginatedResponse(
        data=[
            DocumentResponse(
                id=str(doc.id),
                document_type=doc.document_type,
                source=doc.source,
                s3_bucket=doc.s3_bucket,
                s3_key=doc.s3_key,
                original_filename=doc.original_filename,
                file_size_bytes=doc.file_size_bytes,
                mime_type=doc.mime_type,
                status=doc.status,
                status_message=doc.status_message,
                status_updated_at=doc.status_updated_at,
                image_quality_score=float(doc.image_quality_score) if doc.image_quality_score is not None else None,
                quality_check_passed=doc.quality_check_passed,
                retry_count=doc.retry_count or 0,
                batch_id=str(doc.batch_id) if doc.batch_id else None,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
            for doc in docs
        ],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=max(1, math.ceil(total_items / page_size)),
        ),
    )


# --- Auth (v1: simple token endpoint for testing) ---


@router.post("/auth/token", response_model=TokenResponse)
async def get_token(
    req: TokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Issue a JWT for the test user. V1 only — no MFA, no RBAC enforcement."""
    result = await db.execute(select(User).where(User.email == req.email))
    user = result.scalars().first()

    if not user:
        raise VeridianError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Invalid email or password",
        )

    if not bcrypt.checkpw(req.password.encode("utf-8"), user.password_hash.encode("utf-8")):
        raise VeridianError(
            status_code=401,
            code="UNAUTHORIZED",
            message="Invalid email or password",
        )

    token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role,
    )

    return TokenResponse(access_token=token)


@router.post("/auth/register", response_model=RegisterResponse, status_code=201)
async def register(
    req: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Register a new user. V1 only — open registration for local dev."""
    # Check if email already taken
    result = await db.execute(select(User).where(User.email == req.email))
    if result.scalars().first():
        raise VeridianError(
            status_code=409,
            code="EMAIL_EXISTS",
            message="A user with this email already exists",
        )

    password_hash = bcrypt.hashpw(req.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    user = User(
        email=req.email,
        password_hash=password_hash,
        display_name=req.display_name,
        role="administrator",
    )
    db.add(user)
    await db.flush()

    logger.info("user_registered", user_id=str(user.id), email=user.email)

    return RegisterResponse(
        id=str(user.id),
        email=user.email,
        display_name=user.display_name,
        role=user.role,
    )
