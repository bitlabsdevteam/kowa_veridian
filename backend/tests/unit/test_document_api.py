"""Tests for document upload API endpoints — Task 3."""
import json
import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def mock_db_session():
    """Mock database session."""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.add = MagicMock()
    session.execute = AsyncMock()
    session.get = AsyncMock()
    return session


@pytest.fixture
def mock_s3_client():
    """Mock S3 client."""
    client = MagicMock()
    client.generate_presigned_url = MagicMock(return_value="https://s3.localhost/presigned-url")
    client.head_object = MagicMock(return_value={"ContentLength": 1024, "ContentType": "image/jpeg"})
    return client


@pytest.fixture
def mock_sqs_client():
    """Mock SQS client."""
    client = MagicMock()
    client.send_message = MagicMock(return_value={"MessageId": "test-msg-id-123"})
    return client


@pytest.fixture
def test_user_id():
    return uuid.UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture
def valid_jwt(test_user_id):
    """Create a valid JWT for testing."""
    from veridian.core.auth import create_access_token

    return create_access_token(
        user_id=str(test_user_id),
        email="admin@kowa.co.jp",
        role="administrator",
    )


def _app_with_overrides(mock_db, mock_s3, mock_sqs, valid_jwt_token):
    """Create app with dependency overrides."""
    from veridian.api.deps import get_current_user, get_db, get_s3_client, get_sqs_client
    from veridian.main import app

    async def override_get_db():
        yield mock_db

    def override_get_s3():
        return mock_s3

    def override_get_sqs():
        return mock_sqs

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_s3_client] = override_get_s3
    app.dependency_overrides[get_sqs_client] = override_get_sqs

    return app


# --- Presign Endpoint ---


@pytest.mark.asyncio
async def test_presign_returns_document_id_and_upload_url(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt, test_user_id,
):
    """POST /v1/documents/upload/presign returns document_id and upload_url."""
    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/documents/upload/presign",
            json={
                "filename": "tally_20260401.jpg",
                "content_type": "image/jpeg",
                "file_size": 2048000,
                "source": "web_upload",
            },
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "document_id" in data
    assert "upload_url" in data
    assert "expires_in" in data
    # document_id must be a valid UUID
    uuid.UUID(data["document_id"])

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_presign_rejects_invalid_content_type(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """POST /v1/documents/upload/presign rejects unsupported content types."""
    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/documents/upload/presign",
            json={
                "filename": "document.exe",
                "content_type": "application/x-msdownload",
                "file_size": 1024,
                "source": "web_upload",
            },
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 422
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_presign_rejects_oversized_file(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """POST /v1/documents/upload/presign rejects files over 10MB."""
    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/documents/upload/presign",
            json={
                "filename": "huge.jpg",
                "content_type": "image/jpeg",
                "file_size": 15_000_000,
                "source": "web_upload",
            },
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 422
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_presign_requires_auth(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """POST /v1/documents/upload/presign without auth returns 401."""
    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/documents/upload/presign",
            json={
                "filename": "tally.jpg",
                "content_type": "image/jpeg",
                "file_size": 1024,
                "source": "web_upload",
            },
        )

    assert response.status_code == 401
    app.dependency_overrides.clear()


# --- Confirm Endpoint ---


@pytest.mark.asyncio
async def test_confirm_updates_status_to_queued(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt, test_user_id,
):
    """POST /v1/documents/upload/confirm transitions document to queued and sends SQS message."""
    from veridian.models.document import Document

    doc_id = uuid.uuid4()
    mock_doc = Document(
        id=doc_id,
        source="web_upload",
        s3_bucket="veridian-raw-documents-dev",
        s3_key=f"uploads/{doc_id}/test.jpg",
        original_filename="test.jpg",
        file_size_bytes=2048,
        mime_type="image/jpeg",
        status="uploaded",
        uploader_user_id=test_user_id,
    )
    mock_db_session.get.return_value = mock_doc

    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/documents/upload/confirm",
            json={"document_id": str(doc_id)},
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "queued"

    # Verify SQS message was sent
    mock_sqs_client.send_message.assert_called_once()

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_confirm_rejects_nonexistent_document(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """POST /v1/documents/upload/confirm returns 404 for missing document."""
    mock_db_session.get.return_value = None

    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/documents/upload/confirm",
            json={"document_id": str(uuid.uuid4())},
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 404
    app.dependency_overrides.clear()


# --- Status Endpoint ---


@pytest.mark.asyncio
async def test_status_returns_document_status(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """GET /v1/documents/{id}/status returns status fields."""
    from veridian.models.document import Document

    doc_id = uuid.uuid4()
    now = datetime.now(UTC)
    mock_doc = Document(
        id=doc_id,
        source="web_upload",
        s3_bucket="veridian-raw-documents-dev",
        s3_key=f"uploads/{doc_id}/test.jpg",
        original_filename="test.jpg",
        file_size_bytes=2048,
        mime_type="image/jpeg",
        status="extracting",
        status_message="Running AI extraction",
        status_updated_at=now,
    )
    mock_db_session.get.return_value = mock_doc

    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            f"/v1/documents/{doc_id}/status",
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["document_id"] == str(doc_id)
    assert data["status"] == "extracting"
    assert data["status_message"] == "Running AI extraction"

    app.dependency_overrides.clear()


# --- Document Detail ---


@pytest.mark.asyncio
async def test_get_document_returns_full_detail(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """GET /v1/documents/{id} returns full document detail."""
    from veridian.models.document import Document

    doc_id = uuid.uuid4()
    now = datetime.now(UTC)
    mock_doc = Document(
        id=doc_id,
        document_type="tally_sheet",
        source="web_upload",
        s3_bucket="veridian-raw-documents-dev",
        s3_key=f"uploads/{doc_id}/test.jpg",
        original_filename="test.jpg",
        file_size_bytes=2048,
        mime_type="image/jpeg",
        status="completed",
        status_message="Processing complete",
        status_updated_at=now,
        created_at=now,
        updated_at=now,
    )
    mock_db_session.get.return_value = mock_doc

    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            f"/v1/documents/{doc_id}",
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(doc_id)
    assert data["document_type"] == "tally_sheet"
    assert data["source"] == "web_upload"
    assert data["status"] == "completed"

    app.dependency_overrides.clear()


# --- Document List ---


@pytest.mark.asyncio
async def test_list_documents_returns_paginated(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """GET /v1/documents returns paginated list."""
    from unittest.mock import MagicMock

    # Mock the execute result for count and list queries
    mock_count_result = MagicMock()
    mock_count_result.scalar.return_value = 0
    mock_list_result = MagicMock()
    mock_list_result.scalars.return_value.all.return_value = []
    mock_db_session.execute.side_effect = [mock_count_result, mock_list_result]

    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/v1/documents?page=1&page_size=20",
            headers={"Authorization": f"Bearer {valid_jwt}"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "pagination" in data
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["page_size"] == 20

    app.dependency_overrides.clear()


# --- Auth Token ---


@pytest.mark.asyncio
async def test_auth_token_returns_jwt(
    mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt,
):
    """POST /v1/auth/token returns a valid JWT for the test user."""
    from veridian.models.user import User

    mock_user = User(
        id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
        email="admin@kowa.co.jp",
        password_hash="$2b$12$MYCdLIzMA.eC9048OVDJmOV.A37vKtrRukXn8oO79mFvVjXvwqS2O",
        display_name="Admin",
        role="administrator",
        is_active=True,
    )
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = mock_user
    mock_db_session.execute.return_value = mock_result

    app = _app_with_overrides(mock_db_session, mock_s3_client, mock_sqs_client, valid_jwt)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/v1/auth/token",
            json={"email": "admin@kowa.co.jp", "password": "veridian-admin-2026"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

    app.dependency_overrides.clear()
