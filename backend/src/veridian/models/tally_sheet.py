"""Tally sheet (入庫票) model — TDD Section 4.1.1."""
import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from veridian.models.base import Base, TimestampMixin

VALIDATION_STATUSES = ("pending", "passed", "failed", "overridden")


class TallySheet(TimestampMixin, Base):
    __tablename__ = "tally_sheets"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id"), nullable=False)

    # Extracted fields
    date: Mapped[date | None] = mapped_column(Date, nullable=True)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    supplier_name_raw: Mapped[str | None] = mapped_column(String(255), nullable=True)
    material_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("materials.id"), nullable=True)
    material_type_raw: Mapped[str | None] = mapped_column(String(100), nullable=True)
    material_form_raw: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Weights
    gross_weight_kg: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    tare_weight_kg: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    net_weight_kg: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)

    vehicle_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # AI metadata
    extraction_confidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    validation_errors: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    def __repr__(self) -> str:
        return f"<TallySheet {self.id} doc={self.document_id}>"
