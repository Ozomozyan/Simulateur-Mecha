"""
Tests for Docker deployment files.

These tests verify that the AI API is dockerized and integrated through
the Docker Compose override file.
"""

from __future__ import annotations

from pathlib import Path


def test_ai_dockerfile_exists_and_runs_uvicorn() -> None:
    dockerfile = Path("ai/Dockerfile")

    assert dockerfile.exists()

    content = dockerfile.read_text(encoding="utf-8")

    assert "FROM python:3.11-slim" in content
    assert "uvicorn" in content
    assert "ai.src.api_db:app" in content
    assert "HEALTHCHECK" in content


def test_docker_compose_ai_override_exists() -> None:
    compose_file = Path("stack/docker-compose.ai.yml")

    assert compose_file.exists()

    content = compose_file.read_text(encoding="utf-8")

    assert "ai-api:" in content
    assert "DATABASE_URL" in content
    assert "postgresql://mecha:mecha@postgres:5432/mecha" in content
    assert "8001:8001" in content
    assert "depends_on" in content


def test_dockerignore_keeps_required_artifacts() -> None:
    dockerignore = Path("ai/.dockerignore")

    assert dockerignore.exists()

    content = dockerignore.read_text(encoding="utf-8")

    assert "ai/data/raw/*.csv" in content
    assert "ai/models" not in content
    assert "ai/data/processed" not in content