"""Unit tests for database models — verifies schema, constraints, and relationships."""
import uuid
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from veridian.models import Base
from veridian.models.user import User
from veridian.models.supplier import Supplier
from veridian.models.material import Material
from veridian.models.document import Document
from veridian.models.tally_sheet import TallySheet
from veridian.models.invoice import Invoice, InvoiceLineItem
from veridian.models.delivery_slip import DeliverySlip


# Use synchronous SQLite for fast unit tests (no Docker dependency)
TEST_DB_URL = "sqlite://"


@pytest.fixture(scope="module")
def engine():
    eng = create_engine(TEST_DB_URL)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def session(engine):
    Session_ = sessionmaker(bind=engine)
    sess = Session_()
    yield sess
    sess.rollback()
    sess.close()


# ---------------------------------------------------------------------------
# Table existence
# ---------------------------------------------------------------------------

class TestTableExistence:
    def test_all_tables_created(self, engine):
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        expected = {
            "users", "suppliers", "materials", "documents",
            "tally_sheets", "invoices", "invoice_line_items", "delivery_slips",
        }
        assert expected.issubset(tables), f"Missing tables: {expected - tables}"


# ---------------------------------------------------------------------------
# User model
# ---------------------------------------------------------------------------

class TestUserModel:
    def test_create_user(self, session: Session):
        user = User(
            email="test@kowa.co.jp",
            password_hash="hashed_pw",
            display_name="Test User",
            role="administrator",
        )
        session.add(user)
        session.flush()
        assert user.id is not None
        assert user.is_active is True
        assert user.mfa_enabled is False

    def test_user_email_unique(self, session: Session):
        u1 = User(email="dup@kowa.co.jp", password_hash="h1", display_name="U1", role="administrator")
        u2 = User(email="dup@kowa.co.jp", password_hash="h2", display_name="U2", role="administrator")
        session.add(u1)
        session.flush()
        session.add(u2)
        with pytest.raises(Exception):  # IntegrityError
            session.flush()
        session.rollback()

    def test_user_role_values(self, session: Session):
        """Model should accept all valid roles from TDD."""
        for role in ("warehouse_operator", "back_office_clerk", "operations_manager", "administrator"):
            u = User(
                email=f"{role}@kowa.co.jp",
                password_hash="h",
                display_name=role,
                role=role,
            )
            session.add(u)
            session.flush()
            session.expunge(u)

    def test_user_repr(self, session: Session):
        u = User(email="repr@kowa.co.jp", password_hash="h", display_name="Repr", role="administrator")
        assert "repr@kowa.co.jp" in repr(u)


# ---------------------------------------------------------------------------
# Supplier model
# ---------------------------------------------------------------------------

class TestSupplierModel:
    def test_create_supplier(self, session: Session):
        s = Supplier(
            supplier_code="SUP-001",
            supplier_name="テスト商事",
            supplier_name_kana="テストショウジ",
        )
        session.add(s)
        session.flush()
        assert s.id is not None
        assert s.is_active is True

    def test_supplier_code_unique(self, session: Session):
        s1 = Supplier(supplier_code="UNIQ-001", supplier_name="A")
        s2 = Supplier(supplier_code="UNIQ-001", supplier_name="B")
        session.add(s1)
        session.flush()
        session.add(s2)
        with pytest.raises(Exception):
            session.flush()
        session.rollback()


# ---------------------------------------------------------------------------
# Material model
# ---------------------------------------------------------------------------

class TestMaterialModel:
    def test_create_material(self, session: Session):
        m = Material(
            material_code="MAT-001",
            material_type="HDPE",
            material_form="カタマリ",
            material_name_ja="高密度ポリエチレン カタマリ",
        )
        session.add(m)
        session.flush()
        assert m.id is not None

    def test_material_code_unique(self, session: Session):
        m1 = Material(material_code="UNIQ-M1", material_type="ABS", material_form="ダンゴ", material_name_ja="t1")
        m2 = Material(material_code="UNIQ-M1", material_type="PP", material_form="粉砕", material_name_ja="t2")
        session.add(m1)
        session.flush()
        session.add(m2)
        with pytest.raises(Exception):
            session.flush()
        session.rollback()


# ---------------------------------------------------------------------------
# Document model
# ---------------------------------------------------------------------------

class TestDocumentModel:
    def _make_doc(self, **overrides):
        defaults = dict(
            source="web_upload",
            s3_bucket="veridian-raw-documents-dev",
            s3_key="uploads/test.jpg",
            file_size_bytes=1024000,
            mime_type="image/jpeg",
        )
        defaults.update(overrides)
        return Document(**defaults)

    def test_create_document_defaults(self, session: Session):
        doc = self._make_doc()
        session.add(doc)
        session.flush()
        assert doc.id is not None
        assert doc.status == "uploaded"
        assert doc.retry_count == 0
        assert doc.max_retries == 3
        assert doc.document_type is None  # NULL until classification

    def test_document_status_lifecycle(self, session: Session):
        """All 14 TDD status values should be storable."""
        statuses = [
            "uploaded", "queued", "quality_check", "rejected", "classifying",
            "classified", "extracting", "extracted", "validating", "validated",
            "matching", "completed", "exception", "failed",
        ]
        for i, status in enumerate(statuses):
            doc = self._make_doc(s3_key=f"uploads/status_{i}.jpg", status=status)
            session.add(doc)
            session.flush()
            session.expunge(doc)

    def test_document_type_values(self, session: Session):
        for dtype in ("tally_sheet", "invoice", "delivery_slip"):
            doc = self._make_doc(s3_key=f"uploads/type_{dtype}.jpg", document_type=dtype)
            session.add(doc)
            session.flush()
            session.expunge(doc)

    def test_document_source_values(self, session: Session):
        for src in ("mobile_camera", "web_upload", "email", "batch_upload"):
            doc = self._make_doc(s3_key=f"uploads/src_{src}.jpg", source=src)
            session.add(doc)
            session.flush()
            session.expunge(doc)


# ---------------------------------------------------------------------------
# TallySheet model
# ---------------------------------------------------------------------------

class TestTallySheetModel:
    def test_create_tally_sheet(self, session: Session):
        doc = Document(
            source="mobile_camera", s3_bucket="b", s3_key="ts1.jpg",
            file_size_bytes=500000, mime_type="image/jpeg", document_type="tally_sheet",
        )
        session.add(doc)
        session.flush()

        ts = TallySheet(
            document_id=doc.id,
            date=date(2026, 4, 1),
            supplier_name_raw="テスト商事",
            material_type_raw="HDPE",
            material_form_raw="カタマリ",
            gross_weight_kg=1050.50,
            tare_weight_kg=50.50,
            net_weight_kg=1000.00,
            vehicle_number="品川 300 あ 1234",
        )
        session.add(ts)
        session.flush()
        assert ts.id is not None
        assert ts.validation_status == "pending"

    def test_tally_sheet_document_relationship(self, session: Session):
        doc = Document(
            source="web_upload", s3_bucket="b", s3_key="ts_rel.jpg",
            file_size_bytes=100, mime_type="image/jpeg",
        )
        session.add(doc)
        session.flush()

        ts = TallySheet(document_id=doc.id)
        session.add(ts)
        session.flush()
        assert ts.document_id == doc.id


# ---------------------------------------------------------------------------
# Invoice + LineItem models
# ---------------------------------------------------------------------------

class TestInvoiceModel:
    def test_create_invoice_with_line_items(self, session: Session):
        doc = Document(
            source="email", s3_bucket="b", s3_key="inv1.pdf",
            file_size_bytes=200000, mime_type="application/pdf", document_type="invoice",
        )
        session.add(doc)
        session.flush()

        inv = Invoice(
            document_id=doc.id,
            invoice_number="INV-2026-001",
            invoice_date=date(2026, 4, 1),
            billing_period_start=date(2026, 3, 1),
            billing_period_end=date(2026, 3, 31),
            supplier_name_raw="テスト商事",
            subtotal_jpy=100000,
            tax_rate=10.00,
            tax_amount_jpy=10000,
            total_jpy=110000,
        )
        session.add(inv)
        session.flush()

        li = InvoiceLineItem(
            invoice_id=inv.id,
            line_number=1,
            material_type_raw="HDPE",
            material_form_raw="カタマリ",
            quantity_kg=500.00,
            unit_price_jpy=200.00,
            amount_jpy=100000.00,
        )
        session.add(li)
        session.flush()
        assert inv.id is not None
        assert li.invoice_id == inv.id
        assert inv.match_status == "pending"
        assert inv.validation_status == "pending"

    def test_invoice_match_status_values(self, session: Session):
        for status in ("pending", "full_match", "partial_match", "no_match", "overridden"):
            doc = Document(
                source="web_upload", s3_bucket="b", s3_key=f"inv_ms_{status}.pdf",
                file_size_bytes=100, mime_type="application/pdf",
            )
            session.add(doc)
            session.flush()
            inv = Invoice(document_id=doc.id, match_status=status)
            session.add(inv)
            session.flush()
            session.expunge(inv)


# ---------------------------------------------------------------------------
# DeliverySlip model
# ---------------------------------------------------------------------------

class TestDeliverySlipModel:
    def test_create_delivery_slip(self, session: Session):
        doc = Document(
            source="web_upload", s3_bucket="b", s3_key="ds1.jpg",
            file_size_bytes=300000, mime_type="image/jpeg", document_type="delivery_slip",
        )
        session.add(doc)
        session.flush()

        ds = DeliverySlip(
            document_id=doc.id,
            delivery_slip_number="DS-2026-001",
            delivery_date=date(2026, 4, 1),
            supplier_name_raw="テスト商事",
            material_type_raw="ABS",
            material_form_raw="ダンゴ",
            delivered_weight_kg=750.25,
            notes="テスト配送",
        )
        session.add(ds)
        session.flush()
        assert ds.id is not None
        assert ds.validation_status == "pending"


# ---------------------------------------------------------------------------
# Timestamp mixin
# ---------------------------------------------------------------------------

class TestTimestampMixin:
    def test_created_at_populated(self, session: Session):
        s = Supplier(supplier_code="TS-TIME", supplier_name="Time Test")
        session.add(s)
        session.flush()
        assert s.created_at is not None
        assert s.updated_at is not None
