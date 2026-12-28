# Lightweight Python base image
FROM python:3.12-slim

# Clean, unbuffered Python logs + default runtime env vars
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LOG_LEVEL=INFO \
    MODEL_VERSION=california-rf-docker-v1 \
    MODEL_PATH=/app/model_sklearn110.pkl \
    PORT=8000

WORKDIR /app

# 1) Copy and install dependencies FIRST for Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Create a non-root user for safer container execution
RUN useradd --create-home --shell /bin/bash appuser

# 3) Copy application code and serialized model artifact
COPY logging_config.py main.py model_sklearn110.pkl ./
RUN mkdir -p /app/logs && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Basic health check against /health
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; port=os.getenv('PORT','8000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=3)" || exit 1

# Start FastAPI with uvicorn bound to 0.0.0.0 so host port mapping works
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
