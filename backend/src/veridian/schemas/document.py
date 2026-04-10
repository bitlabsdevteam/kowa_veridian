"""Document API schemas per TDD 5.2."""
import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from veridian.schemas.common import ALLOWED_CONTENT_TYPES, MAX_FILE_SIZE

ALLOWED_ROLES = {"warehouse_operator", "back_office_clerk", "operations_manager", "administrator"}

ALLOWED_SOURCES = {"mobile_camera", "web_upload", "email", "batch_upload"}


class PresignRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    content_type: str
    file_size: int = Field(..., gt=0)
    source: str

    @field_validator("content_type")
    @classmethod
    def validate_content_type(cls, v: str) -> str:
        if v not in ALLOWED_CONTENT_TYPES:
            raise ValueError(f"Unsupported content type: {v}. Allowed: {', '.join(sorted(ALLOWED_CONTENT_TYPES))}")
        return v

    @field_validator("file_size")
    @classmethod
    def validate_file_size(cls, v: int) -> int:
        if v > MAX_FILE_SIZE:
            raise ValueError(f"File size {v} exceeds maximum of {MAX_FILE_SIZE} bytes (10 MB)")
        return v

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        if v not in ALLOWED_SOURCES:
            raise ValueError(f"Invalid source: {v}. Allowed: {', '.join(sorted(ALLOWED_SOURCES))}")
        return v


class PresignResponse(BaseModel):
    document_id: str
    upload_url: str
    expires_in: int


class ConfirmRequest(BaseModel):
    document_id: str

    @field_validator("document_id")
    @classmethod
    def validate_uuid(cls, v: str) -> str:
        uuid.UUID(v)  # Raises ValueError if invalid
        return v


class StatusResponse(BaseModel):
    document_id: str
    status: str
    status_message: str | None = None
    status_updated_at: datetime | None = None


class DocumentResponse(BaseModel):
    id: str
    document_type: str | None = None
    source: str
    s3_bucket: str
    s3_key: str
    original_filename: str | None = None
    file_size_bytes: int
    mime_type: str
    status: str
    status_message: str | None = None
    status_updated_at: datetime | None = None
    image_quality_score: float | None = None
    quality_check_passed: bool | None = None
    retry_count: int = 0
    batch_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class TokenRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str = Field(..., min_length=1, max_length=255)


class RegisterResponse(BaseModel):
    id: str
    email: str
    display_name: str
    role: str
