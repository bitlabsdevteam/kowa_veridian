"""Invoice (請求書) and line item models — TDD Section 4.1.1."""
import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from veridian.models.base import Base, TimestampMixin

VALIDATION_STATUSES = ("pending", "passed", "failed", "overridden")
MATCH_STATUSES = ("pending", "full_match", "partial_match", "no_match", "overridden")


class Invoice(TimestampMixin, Base):
    __tablename__ = "invoices"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id"), nullable=False)

    # Extracted fields
    invoice_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    invoice_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    billing_period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    billing_period_end: Mapped[date | None] = mapped_column(Date, nullable=True)

    supplier_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    supplier_name_raw: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Totals
    subtotal_jpy: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    tax_rate: Mapped[float | None] = mapped_column(Numeric(4, 2), nullable=True)
    tax_amount_jpy: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    total_jpy: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)

    # AI metadata
    extraction_confidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    validation_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    validation_errors: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    match_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    match_details: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Relationships
    line_items: Mapped[list["InvoiceLineItem"]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Invoice {self.invoice_number} doc={self.document_id}>"


class InvoiceLineItem(Base):
    __tablename__ = "invoice_line_items"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    invoice_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("invoices.id"), nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)

    # Extracted fields
    material_type_raw: Mapped[str | None] = mapped_column(String(100), nullable=True)
    material_form_raw: Mapped[str | None] = mapped_column(String(100), nullable=True)
    material_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("materials.id"), nullable=True)

    quantity_kg: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    unit_price_jpy: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    amount_jpy: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)

    extraction_confidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at = TimestampMixin.created_at

    # Relationships
    invoice: Mapped["Invoice"] = relationship(back_populates="line_items")

    def __repr__(self) -> str:
        return f"<InvoiceLineItem line={self.line_number} invoice={self.invoice_id}>"
