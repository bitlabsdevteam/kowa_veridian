"""Tests for configuration module."""
import os
import pytest


def test_config_loads_defaults():
    """Config should load with sensible defaults for local dev."""
    from veridian.config import Settings

    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://test:test@localhost:5432/veridian",
        JWT_SECRET_KEY="test-secret-key-for-testing-only",
    )
    assert settings.AWS_REGION == "ap-northeast-1"
    assert settings.RAW_BUCKET == "veridian-raw-documents-dev"
    assert settings.PROCESSED_BUCKET == "veridian-processed-dev"
    assert settings.BEDROCK_ENABLED is False
    assert settings.LOG_LEVEL == "INFO"


def test_config_localstack_endpoint():
    """Config should support LocalStack endpoint override."""
    from veridian.config import Settings

    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://test:test@localhost:5432/veridian",
        AWS_ENDPOINT_URL="http://localhost:4566",
        JWT_SECRET_KEY="test-secret-key-for-testing-only",
    )
    assert settings.AWS_ENDPOINT_URL == "http://localhost:4566"


def test_config_requires_database_url(monkeypatch):
    """Config must require DATABASE_URL."""
    from veridian.config import Settings

    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(Exception):
        Settings(JWT_SECRET_KEY="test", _env_file=None)


def test_config_requires_jwt_secret(monkeypatch):
    """Config must require JWT_SECRET_KEY."""
    from veridian.config import Settings

    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(Exception):
        Settings(DATABASE_URL="postgresql+asyncpg://test:test@localhost:5432/veridian", _env_file=None)
