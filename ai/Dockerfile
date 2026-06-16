# MSPR 2 MECHA - Dockerfile API IA
#
# This image runs the FastAPI service exposing the MECHA Hybrid Risk Engine.
#
# Build context must be the repository root:
#
# docker compose -f stack/docker-compose.yml -f stack/docker-compose.ai.yml up -d --build ai-api

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

# Create a non-root user for safer execution.
RUN useradd --create-home --shell /bin/bash appuser

# Copy only dependency file first for Docker cache efficiency.
COPY ai/requirements.txt /app/ai/requirements.txt

RUN python -m pip install --upgrade pip \
    && pip install -r /app/ai/requirements.txt

# Copy application code and needed project files.
COPY ai /app/ai
COPY stack/postgres/ai /app/stack/postgres/ai

# Ensure Python packages are importable.
RUN touch /app/ai/__init__.py \
    && touch /app/ai/src/__init__.py \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/health', timeout=5).read()" || exit 1

CMD ["python", "-m", "uvicorn", "ai.src.api_db:app", "--host", "0.0.0.0", "--port", "8001"]