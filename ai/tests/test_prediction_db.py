"""
Integration tests for PostgreSQL prediction storage.

These tests are optional.
They are skipped automatically if PostgreSQL is not reachable.

To run them with Docker:

cd stack
docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d postgres
cd ..
pytest ai/tests/test_prediction_db.py -m integration
"""

from __future__ import annotations

import pytest

from ai.src.prediction_db import (
    check_db_health,
    fetch_latest_predictions,
    init_prediction_schema,
    insert_prediction,
)


pytestmark = pytest.mark.integration


def require_postgres() -> None:
    try:
        check_db_health()
    except Exception as error:
        pytest.skip(f"PostgreSQL is not reachable: {error}")


def test_db_health_if_postgres_available() -> None:
    require_postgres()

    health = check_db_health()

    assert health["status"] == "ok"
    assert "database_url" in health


def test_db_schema_init_if_postgres_available() -> None:
    require_postgres()

    result = init_prediction_schema()

    assert result["status"] == "ok"
    assert "AI prediction schema initialized" in result["message"]


def test_insert_prediction_if_postgres_available() -> None:
    require_postgres()
    init_prediction_schema()

    prediction = {
        "plant_code": "TEST_PLANT",
        "line_code": "TEST_LINE",
        "machine_code": "TEST_MACHINE",
        "model_name": "pytest_model",
        "model_version": "test",
        "risk_score": 0.42,
        "risk_level": "normal",
        "failure_next_24h": False,
        "main_factors": ["pytest smoke test"],
        "recommendation": "No action required",
    }

    source_request = {
        "test": True,
        "_hybrid_engine_details": {
            "engine_mode": "pytest",
            "failure_probability": 0.30,
            "anomaly_score": 0.20,
            "degradation_index": 0.10,
        },
    }

    row = insert_prediction(
        prediction=prediction,
        source_request=source_request,
    )

    assert row["prediction_id"] > 0
    assert row["plant_code"] == "TEST_PLANT"
    assert row["machine_code"] == "TEST_MACHINE"
    assert row["risk_level"] == "normal"


def test_fetch_latest_predictions_if_postgres_available() -> None:
    require_postgres()
    init_prediction_schema()

    rows = fetch_latest_predictions(limit=5)

    assert isinstance(rows, list)