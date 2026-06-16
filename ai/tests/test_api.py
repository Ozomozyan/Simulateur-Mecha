"""
Tests for ai/src/api.py

These tests use FastAPI TestClient.
They work best after the artifacts have been generated:

python ai/src/generate_ai_dataset.py
python ai/src/prepare_dataset.py
python ai/src/train_models.py
python -m ai.src.train_risk_engine
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ai.src.api import app


@pytest.fixture()
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


def test_api_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert "status" in data
    assert "model_loaded" in data
    assert "engine_mode" in data
    assert "hybrid_engine_loaded" in data


def test_api_model_info_if_model_loaded(client: TestClient) -> None:
    health = client.get("/health").json()

    if not health.get("model_loaded"):
        pytest.skip(f"Model artifacts not loaded: {health.get('load_error')}")

    response = client.get("/model-info")

    assert response.status_code == 200

    data = response.json()

    assert data["target"] == "failure_next_24h"
    assert data["feature_count"] > 0
    assert "artifacts" in data


def test_api_demo_normal_machine_if_model_loaded(client: TestClient) -> None:
    health = client.get("/health").json()

    if not health.get("model_loaded"):
        pytest.skip(f"Model artifacts not loaded: {health.get('load_error')}")

    response = client.get("/demo/normal-machine")

    assert response.status_code == 200

    data = response.json()

    assert data["plant_code"] == "PLANT_FR_LYO"
    assert data["machine_code"] == "CNC-01"
    assert data["risk_level"] in {"normal", "warning", "critical"}
    assert 0 <= data["risk_score"] <= 1
    assert "recommendation" in data


def test_api_demo_zaz_cnc02_if_model_loaded(client: TestClient) -> None:
    health = client.get("/health").json()

    if not health.get("model_loaded"):
        pytest.skip(f"Model artifacts not loaded: {health.get('load_error')}")

    response = client.get("/demo/zaz-cnc02")

    assert response.status_code == 200

    data = response.json()

    assert data["plant_code"] == "PLANT_ES_ZAZ"
    assert data["machine_code"] == "CNC-02"
    assert data["risk_level"] in {"normal", "warning", "critical"}
    assert 0 <= data["risk_score"] <= 1
    assert "main_factors" in data
    assert isinstance(data["main_factors"], list)


def test_api_predict_endpoint_if_model_loaded(client: TestClient) -> None:
    health = client.get("/health").json()

    if not health.get("model_loaded"):
        pytest.skip(f"Model artifacts not loaded: {health.get('load_error')}")

    payload = {
        "plant_code": "PLANT_ES_ZAZ",
        "plant_name": "MECHA_ES_Zaragoza",
        "country": "Spain",
        "line_code": "LINE_ES_B_PM",
        "line_name": "Precision Machining B",
        "machine_code": "CNC-02",
        "machine_type": "CNC",
        "machine_role": "Finishing machining",
        "state": "RUN",
        "shift": "afternoon",
        "temperature_c": 41.2,
        "vibration_rms": 0.34,
        "power_kw": 8.1,
        "cycle_time_s": 66.0,
        "good_count": 13,
        "scrap_count": 2,
        "days_since_maintenance": 82,
        "downtime_last_24h_min": 45.0,
        "hour": 15,
        "day_of_week": 2,
        "temperature_c_rolling_1h": 40.6,
        "temperature_c_rolling_6h": 38.4,
        "vibration_rms_rolling_1h": 0.32,
        "vibration_rms_rolling_6h": 0.23,
        "power_kw_rolling_1h": 7.9,
        "power_kw_rolling_6h": 6.9,
        "cycle_time_s_rolling_1h": 66.0,
        "cycle_time_s_rolling_6h": 59.0
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["plant_code"] == "PLANT_ES_ZAZ"
    assert data["machine_code"] == "CNC-02"
    assert 0 <= data["risk_score"] <= 1
    assert data["risk_level"] in {"normal", "warning", "critical"}