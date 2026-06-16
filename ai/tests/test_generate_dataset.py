"""
Tests for ai/src/generate_ai_dataset.py
"""

from __future__ import annotations

import pandas as pd

from ai.src.generate_ai_dataset import (
    RAW_COLUMNS,
    add_features_and_labels,
    clean_raw_dataset,
    generate_raw_dataset,
)


def test_generate_raw_dataset_has_expected_columns() -> None:
    raw_df = generate_raw_dataset(
        days=7,
        freq_min=60,
        seed=42,
    )

    assert not raw_df.empty

    for column in RAW_COLUMNS:
        assert column in raw_df.columns


def test_generate_raw_dataset_has_expected_mecha_context() -> None:
    raw_df = generate_raw_dataset(
        days=7,
        freq_min=60,
        seed=42,
    )

    assert raw_df["plant_code"].nunique() == 5
    assert set(raw_df["machine_code"].unique()) == {"CNC-01", "CNC-02", "QC-01"}
    assert "PLANT_ES_ZAZ" in set(raw_df["plant_code"])
    assert "PLANT_FR_TLS" in set(raw_df["plant_code"])


def test_clean_raw_dataset_removes_invalid_sensor_values() -> None:
    raw_df = generate_raw_dataset(
        days=7,
        freq_min=60,
        seed=42,
    )

    cleaned_df = clean_raw_dataset(raw_df)

    assert cleaned_df["temperature_c"].isna().sum() == 0
    assert cleaned_df["power_kw"].min() >= 0
    assert cleaned_df["vibration_rms"].min() >= 0
    assert cleaned_df["vibration_rms"].max() <= 0.75
    assert cleaned_df["cycle_time_s"].min() >= 0


def test_add_features_and_labels_creates_target_and_risk_columns() -> None:
    raw_df = generate_raw_dataset(
        days=14,
        freq_min=60,
        seed=42,
    )

    cleaned_df = clean_raw_dataset(raw_df)

    processed_df = add_features_and_labels(
        cleaned_df=cleaned_df,
        freq_min=60,
    )

    expected_columns = [
        "temperature_c_rolling_1h",
        "temperature_c_rolling_6h",
        "vibration_rms_rolling_1h",
        "vibration_rms_rolling_6h",
        "power_kw_rolling_1h",
        "power_kw_rolling_6h",
        "cycle_time_s_rolling_1h",
        "cycle_time_s_rolling_6h",
        "downtime_last_24h_min",
        "sensor_anomaly_count",
        "failure_next_24h",
        "risk_score_simulated",
        "risk_level",
        "recommendation",
    ]

    for column in expected_columns:
        assert column in processed_df.columns

    assert set(processed_df["failure_next_24h"].unique()).issubset({0, 1})
    assert set(processed_df["risk_level"].unique()).issubset(
        {"normal", "warning", "critical"}
    )


def test_processed_dataset_contains_positive_and_negative_examples(
    sample_processed_df: pd.DataFrame,
) -> None:
    target_values = set(sample_processed_df["failure_next_24h"].unique())

    assert 0 in target_values
    assert 1 in target_values