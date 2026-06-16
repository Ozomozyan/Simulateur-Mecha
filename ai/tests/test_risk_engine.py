"""
Tests for ai/src/mecha_risk_engine.py
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd

from ai.src.mecha_risk_engine import (
    ENGINE_NAME,
    ENGINE_VERSION,
    MechaHybridRiskEngine,
    load_risk_engine,
    save_risk_engine,
)


def test_risk_engine_can_fit_and_predict(
    sample_modeling_data: tuple[pd.DataFrame, pd.DataFrame, list[str]],
) -> None:
    train_df, test_df, feature_columns = sample_modeling_data

    engine = MechaHybridRiskEngine(
        feature_columns=feature_columns,
        random_state=42,
    )

    engine.fit(train_df)

    predictions_df = engine.predict_dataframe(test_df.head(20))

    expected_columns = [
        "model_name",
        "model_version",
        "failure_probability",
        "anomaly_score",
        "degradation_index",
        "final_risk_score",
        "risk_level",
        "failure_next_24h",
        "main_factors",
        "recommendation",
    ]

    for column in expected_columns:
        assert column in predictions_df.columns

    assert predictions_df["model_name"].iloc[0] == ENGINE_NAME
    assert predictions_df["model_version"].iloc[0] == ENGINE_VERSION

    assert predictions_df["final_risk_score"].between(0, 1).all()
    assert predictions_df["failure_probability"].between(0, 1).all()
    assert predictions_df["anomaly_score"].between(0, 1).all()
    assert predictions_df["degradation_index"].between(0, 1).all()

    assert set(predictions_df["risk_level"].unique()).issubset(
        {"normal", "warning", "critical"}
    )


def test_risk_engine_metadata_is_available(
    sample_modeling_data: tuple[pd.DataFrame, pd.DataFrame, list[str]],
) -> None:
    train_df, _, feature_columns = sample_modeling_data

    engine = MechaHybridRiskEngine(
        feature_columns=feature_columns,
        random_state=42,
    )

    engine.fit(train_df)

    metadata = engine.get_metadata()

    assert metadata["engine_name"] == ENGINE_NAME
    assert metadata["engine_version"] == ENGINE_VERSION
    assert metadata["is_fitted"] is True
    assert metadata["feature_count"] == len(feature_columns)
    assert "weights" in metadata
    assert "thresholds" in metadata


def test_risk_engine_can_be_saved_and_loaded(
    sample_modeling_data: tuple[pd.DataFrame, pd.DataFrame, list[str]],
) -> None:
    train_df, test_df, feature_columns = sample_modeling_data

    engine = MechaHybridRiskEngine(
        feature_columns=feature_columns,
        random_state=42,
    )

    engine.fit(train_df)

    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "mecha_risk_engine.joblib"

        save_risk_engine(engine, path)

        loaded_engine = load_risk_engine(path)

        predictions_df = loaded_engine.predict_dataframe(test_df.head(5))

        assert not predictions_df.empty
        assert predictions_df["final_risk_score"].between(0, 1).all()


def test_risk_engine_feature_importance(
    sample_modeling_data: tuple[pd.DataFrame, pd.DataFrame, list[str]],
) -> None:
    train_df, _, feature_columns = sample_modeling_data

    engine = MechaHybridRiskEngine(
        feature_columns=feature_columns,
        random_state=42,
    )

    engine.fit(train_df)

    importance_df = engine.get_feature_importance_dataframe()

    assert not importance_df.empty
    assert "feature" in importance_df.columns
    assert "importance" in importance_df.columns
    assert len(importance_df) == len(feature_columns)