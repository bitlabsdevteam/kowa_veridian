"""Document model — TDD Section 4.1.1.

Status lifecycle: uploaded → queued → quality_check → classifying → extracting
                  → validating → matching → completed | exception | rejected | failed
"""
import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    TIMESTAMP,
    BigInteger,
    Boolean,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from veridian.models.base import Base, TimestampMixin

# Valid values for CHECK constraints (used in migration + validation)
DOCUMENT_TYPES = ("tally_sheet", "invoice", "delivery_slip")
DOCUMENT_SOURCES = ("mobile_camera", "web_upload", "email", "batch_upload")
DOCUMENT_STATUSES = (
    "uploaded", "queued", "quality_check", "rejected", "classifying",
    "classified", "extracting", "extracted", "validating", "validated",
    "matching", "completed", "exception", "failed", "archived",
)


class Document(TimestampMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        Index("idx_documents_status", "status"),
        Index("idx_documents_status_updated", "status", "status_updated_at"),
        Index("idx_documents_type", "document_type"),
        Index("idx_documents_created", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # Classification (NULL until classification completes)
    document_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False)

    # S3 location
    s3_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)

    # Uploader (FK to users — nullable for system-ingested docs)
    uploader_user_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)

    # Image quality assessment
    image_quality_score: Mapped[float | None] = mapped_column(Numeric(3, 2), nullable=True)
    image_quality_details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    quality_check_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    # Pipeline status tracking
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="uploaded")
    status_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    # Queue tracking
    ingestion_queue_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    processing_queue_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Batch tracking
    batch_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    batch_sequence: Mapped[int | None] = mapped_column(Integer, nullable=True)

    def __repr__(self) -> str:
        return f"<Document {self.id} type={self.document_type} status={self.status}>"
