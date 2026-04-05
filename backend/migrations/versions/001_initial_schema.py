"""Initial schema — 8 critical-path tables per TDD Section 4.1.1.

Revision ID: 001
Revises: None
Create Date: 2026-04-05

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- users ---
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column(
            "role", sa.String(30), nullable=False,
        ),
        sa.Column("mfa_enabled", sa.Boolean, server_default="false"),
        sa.Column("mfa_secret", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("last_login_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "role IN ('warehouse_operator', 'back_office_clerk', 'operations_manager', 'administrator')",
            name="ck_users_role",
        ),
    )

    # --- suppliers ---
    op.create_table(
        "suppliers",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("supplier_code", sa.String(50), unique=True, nullable=False),
        sa.Column("supplier_name", sa.String(255), nullable=False),
        sa.Column("supplier_name_kana", sa.String(255), nullable=True),
        sa.Column("contact_email", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- materials ---
    op.create_table(
        "materials",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("material_code", sa.String(50), unique=True, nullable=False),
        sa.Column("material_type", sa.String(50), nullable=False),
        sa.Column("material_form", sa.String(50), nullable=False),
        sa.Column("material_name_ja", sa.String(255), nullable=False),
        sa.Column("material_name_en", sa.String(255), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- documents ---
    op.create_table(
        "documents",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_type", sa.String(20), nullable=True),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("s3_bucket", sa.String(255), nullable=False),
        sa.Column("s3_key", sa.String(1024), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger, nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("uploader_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        # Image quality
        sa.Column("image_quality_score", sa.Numeric(3, 2), nullable=True),
        sa.Column("image_quality_details", JSONB, nullable=True),
        sa.Column("quality_check_passed", sa.Boolean, nullable=True),
        # Pipeline status
        sa.Column("status", sa.String(30), nullable=False, server_default="uploaded"),
        sa.Column("status_message", sa.Text, nullable=True),
        sa.Column("status_updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        # Queue tracking
        sa.Column("ingestion_queue_message_id", sa.String(255), nullable=True),
        sa.Column("processing_queue_message_id", sa.String(255), nullable=True),
        sa.Column("retry_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer, nullable=False, server_default="3"),
        sa.Column("last_error", sa.Text, nullable=True),
        # Batch
        sa.Column("batch_id", UUID(as_uuid=True), nullable=True),
        sa.Column("batch_sequence", sa.Integer, nullable=True),
        # Timestamps
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        # CHECK constraints
        sa.CheckConstraint(
            "document_type IN ('tally_sheet', 'invoice', 'delivery_slip')",
            name="ck_documents_type",
        ),
        sa.CheckConstraint(
            "source IN ('mobile_camera', 'web_upload', 'email', 'batch_upload')",
            name="ck_documents_source",
        ),
        sa.CheckConstraint(
            "status IN ('uploaded', 'queued', 'quality_check', 'rejected', 'classifying', "
            "'classified', 'extracting', 'extracted', 'validating', 'validated', "
            "'matching', 'completed', 'exception', 'failed', 'archived')",
            name="ck_documents_status",
        ),
    )
    op.create_index("idx_documents_status", "documents", ["status"])
    op.create_index("idx_documents_status_updated", "documents", ["status", "status_updated_at"])
    op.create_index("idx_documents_type", "documents", ["document_type"])
    op.create_index("idx_documents_created", "documents", ["created_at"])
    op.create_index("idx_documents_batch", "documents", ["batch_id"], postgresql_where=sa.text("batch_id IS NOT NULL"))
    op.create_index("idx_documents_uploader", "documents", ["uploader_user_id", sa.text("created_at DESC")])

    # --- tally_sheets ---
    op.create_table(
        "tally_sheets",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("documents.id"), nullable=False),
        sa.Column("date", sa.Date, nullable=True),
        sa.Column("supplier_id", UUID(as_uuid=True), sa.ForeignKey("suppliers.id"), nullable=True),
        sa.Column("supplier_name_raw", sa.String(255), nullable=True),
        sa.Column("material_id", UUID(as_uuid=True), sa.ForeignKey("materials.id"), nullable=True),
        sa.Column("material_type_raw", sa.String(100), nullable=True),
        sa.Column("material_form_raw", sa.String(100), nullable=True),
        sa.Column("gross_weight_kg", sa.Numeric(10, 2), nullable=True),
        sa.Column("tare_weight_kg", sa.Numeric(10, 2), nullable=True),
        sa.Column("net_weight_kg", sa.Numeric(10, 2), nullable=True),
        sa.Column("vehicle_number", sa.String(50), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("extraction_confidence", JSONB, nullable=True),
        sa.Column("validation_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("validation_errors", JSONB, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "validation_status IN ('pending', 'passed', 'failed', 'overridden')",
            name="ck_tally_sheets_validation_status",
        ),
    )

    # --- invoices ---
    op.create_table(
        "invoices",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("documents.id"), nullable=False),
        sa.Column("invoice_number", sa.String(100), nullable=True),
        sa.Column("invoice_date", sa.Date, nullable=True),
        sa.Column("billing_period_start", sa.Date, nullable=True),
        sa.Column("billing_period_end", sa.Date, nullable=True),
        sa.Column("supplier_id", UUID(as_uuid=True), sa.ForeignKey("suppliers.id"), nullable=True),
        sa.Column("supplier_name_raw", sa.String(255), nullable=True),
        sa.Column("subtotal_jpy", sa.Numeric(14, 2), nullable=True),
        sa.Column("tax_rate", sa.Numeric(4, 2), nullable=True),
        sa.Column("tax_amount_jpy", sa.Numeric(14, 2), nullable=True),
        sa.Column("total_jpy", sa.Numeric(14, 2), nullable=True),
        sa.Column("extraction_confidence", JSONB, nullable=True),
        sa.Column("validation_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("validation_errors", JSONB, nullable=True),
        sa.Column("match_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("match_details", JSONB, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "validation_status IN ('pending', 'passed', 'failed', 'overridden')",
            name="ck_invoices_validation_status",
        ),
        sa.CheckConstraint(
            "match_status IN ('pending', 'full_match', 'partial_match', 'no_match', 'overridden')",
            name="ck_invoices_match_status",
        ),
    )

    # --- invoice_line_items ---
    op.create_table(
        "invoice_line_items",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("invoice_id", UUID(as_uuid=True), sa.ForeignKey("invoices.id"), nullable=False),
        sa.Column("line_number", sa.Integer, nullable=False),
        sa.Column("material_type_raw", sa.String(100), nullable=True),
        sa.Column("material_form_raw", sa.String(100), nullable=True),
        sa.Column("material_id", UUID(as_uuid=True), sa.ForeignKey("materials.id"), nullable=True),
        sa.Column("quantity_kg", sa.Numeric(10, 2), nullable=True),
        sa.Column("unit_price_jpy", sa.Numeric(12, 2), nullable=True),
        sa.Column("amount_jpy", sa.Numeric(14, 2), nullable=True),
        sa.Column("extraction_confidence", JSONB, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # --- delivery_slips ---
    op.create_table(
        "delivery_slips",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("documents.id"), nullable=False),
        sa.Column("delivery_slip_number", sa.String(100), nullable=True),
        sa.Column("delivery_date", sa.Date, nullable=True),
        sa.Column("supplier_id", UUID(as_uuid=True), sa.ForeignKey("suppliers.id"), nullable=True),
        sa.Column("supplier_name_raw", sa.String(255), nullable=True),
        sa.Column("material_type_raw", sa.String(100), nullable=True),
        sa.Column("material_form_raw", sa.String(100), nullable=True),
        sa.Column("material_id", UUID(as_uuid=True), sa.ForeignKey("materials.id"), nullable=True),
        sa.Column("delivered_weight_kg", sa.Numeric(10, 2), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("extraction_confidence", JSONB, nullable=True),
        sa.Column("validation_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("validation_errors", JSONB, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "validation_status IN ('pending', 'passed', 'failed', 'overridden')",
            name="ck_delivery_slips_validation_status",
        ),
    )


def downgrade() -> None:
    op.drop_table("delivery_slips")
    op.drop_table("invoice_line_items")
    op.drop_table("invoices")
    op.drop_table("tally_sheets")
    op.drop_index("idx_documents_uploader", table_name="documents")
    op.drop_index("idx_documents_batch", table_name="documents")
    op.drop_index("idx_documents_created", table_name="documents")
    op.drop_index("idx_documents_type", table_name="documents")
    op.drop_index("idx_documents_status_updated", table_name="documents")
    op.drop_index("idx_documents_status", table_name="documents")
    op.drop_table("documents")
    op.drop_table("materials")
    op.drop_table("suppliers")
    op.drop_table("users")
