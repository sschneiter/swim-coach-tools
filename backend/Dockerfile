FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps for PyMuPDF and httpx
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libmupdf-dev \
        ca-certificates \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY app ./app

# Install the project itself (which pulls in all runtime deps via pyproject)
RUN pip install --upgrade pip && pip install .

EXPOSE 8000

# Stripe expects raw bytes for signature verification; uvicorn handles that fine.
# Single worker is the simplest baseline; bump --workers once you have traffic
# and confirm Anthropic calls aren't blocking the loop.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
