"""Tests for structured logging configuration."""
import io
import json
import logging


def test_structlog_json_output():
    """Structured logging should produce JSON with required fields."""
    from veridian.core.logging import setup_logging

    log_capture = io.StringIO()
    setup_logging("test-service", "INFO", stream=log_capture)

    import structlog
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(service="test-service")
    logger = structlog.get_logger()
    logger.info("test message", trace_id="abc-123")

    output = log_capture.getvalue().strip()

    assert output, "Expected log output but got nothing"
    log_data = json.loads(output.split("\n")[-1])

    assert log_data["event"] == "test message"
    assert log_data["service"] == "test-service"
    assert "timestamp" in log_data
    assert log_data["trace_id"] == "abc-123"


def test_structlog_level_filtering():
    """Logging should respect configured log level."""
    from veridian.core.logging import setup_logging

    log_capture = io.StringIO()
    setup_logging("test-service", "WARNING", stream=log_capture)

    import structlog
    logger = structlog.get_logger()
    logger.info("should not appear")

    output = log_capture.getvalue()

    assert "should not appear" not in output
