"""Tests for custom exceptions and error response format."""
import pytest
from httpx import AsyncClient, ASGITransport


def test_error_response_format():
    """ErrorResponse should match TDD 5.3 format."""
    from veridian.core.exceptions import ErrorResponse

    err = ErrorResponse(code="VALIDATION_ERROR", message="Bad input", details={"field": "name"})
    assert err.code == "VALIDATION_ERROR"
    assert err.message == "Bad input"
    assert err.details == {"field": "name"}


def test_veridian_exception():
    """VeridianError should carry code, message, status_code."""
    from veridian.core.exceptions import VeridianError

    exc = VeridianError(
        status_code=404,
        code="NOT_FOUND",
        message="Document not found",
    )
    assert exc.status_code == 404
    assert exc.code == "NOT_FOUND"
    assert exc.message == "Document not found"


@pytest.mark.asyncio
async def test_exception_handler_returns_json():
    """VeridianError should be caught and returned as JSON error response."""
    from fastapi import FastAPI
    from veridian.core.exceptions import VeridianError, register_exception_handlers

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/fail")
    async def fail():
        raise VeridianError(status_code=422, code="TEST_ERROR", message="test failure")

    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/fail")

    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "TEST_ERROR"
    assert data["error"]["message"] == "test failure"
