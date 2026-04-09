"""Tests for Task 10 — Bare-bones upload web page and static file serving."""
import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def app():
    """Import the FastAPI app."""
    from veridian.main import app
    return app


@pytest.mark.asyncio
async def test_root_serves_html(app):
    """GET / should return the upload page HTML."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "VERIDIAN" in response.text
    assert "data-testid" in response.text


@pytest.mark.asyncio
async def test_static_index_accessible(app):
    """GET /static/index.html should serve the upload page."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/static/index.html")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


@pytest.mark.asyncio
async def test_upload_page_has_required_elements(app):
    """The upload page must contain essential UI elements."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/")

    html = response.text
    # File input
    assert 'data-testid="file-input"' in html
    # Upload button
    assert 'data-testid="upload-btn"' in html
    # Status display area
    assert 'data-testid="status-display"' in html
    # Results area
    assert 'data-testid="results-display"' in html
    # Drag-and-drop zone
    assert 'data-testid="drop-zone"' in html


@pytest.mark.asyncio
async def test_upload_page_has_api_endpoints(app):
    """The upload page JS must reference the correct API endpoints."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/")

    html = response.text
    assert "/v1/documents/upload/presign" in html
    assert "/v1/documents/upload/confirm" in html
    assert "/v1/documents/" in html  # status polling
    assert "/v1/auth/token" in html


@pytest.mark.asyncio
async def test_health_still_works(app):
    """Ensure mounting static files doesn't break existing endpoints."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_api_routes_still_accessible(app):
    """Ensure /v1/ API routes still exist (not shadowed by static mount)."""
    # Check that the route exists in the app's routes
    route_paths = []
    for route in app.routes:
        if hasattr(route, "path"):
            route_paths.append(route.path)
        if hasattr(route, "routes"):
            for sub in route.routes:
                if hasattr(sub, "path"):
                    route_paths.append(sub.path)

    # The /v1 prefix router should still be mounted
    assert any("/v1" in p for p in route_paths) or any(
        hasattr(r, "prefix") and r.prefix == "/v1" for r in app.routes
        if hasattr(r, "prefix")
    )
