# Multi-stage Dockerfile for VERIDIAN backend
# Used for both Lambda container images and ECS Fargate tasks

# ── Stage 1: Dependencies ──
FROM python:3.12-slim AS deps

WORKDIR /app

# Install system dependencies for Pillow and asyncpg
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    libjpeg62-turbo-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
COPY src/ src/
RUN pip install --no-cache-dir ".[dev]" 2>/dev/null || pip install --no-cache-dir .

# ── Stage 2: Application ──
FROM python:3.12-slim AS app

WORKDIR /app

# Runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    libjpeg62-turbo \
    zlib1g \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from deps stage
COPY --from=deps /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

# Copy application source
COPY src/ src/
COPY migrations/ migrations/
COPY alembic.ini .

ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1

# Default: run API server
CMD ["uvicorn", "veridian.main:app", "--host", "0.0.0.0", "--port", "8000"]
