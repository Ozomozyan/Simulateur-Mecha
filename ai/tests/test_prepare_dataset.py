"""
Tests for ai/src/prepare_dataset.py
"""

from __future__ import annotations

import pandas as pd

from ai.src.prepare_dataset import (
    CATEGORICAL_FEATURES,
    LEAKAGE_OR_EXCLUDED_COLUMNS,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
    build_modeling_dataset,
    build_preparation_report,
    temporal_train_test_split,
)


def test_build_modeling_dataset_creates_features(
    sample_processed_df: pd.DataFrame,
) -> None:
    modeling_df, feature_columns = build_modeling_dataset(sample_processed_df)

    assert not modeling_df.empty
    assert len(feature_columns) > 0
    assert TARGET_COLUMN in modeling_df.columns

    for feature in NUMERIC_FEATURES:
        assert feature in feature_columns

    encoded_columns = [
        column for column in feature_columns
        if any(column.startswith(f"{cat}_") for cat in CATEGORICAL_FEATURES)
    ]

    assert encoded_columns


def test_feature_columns_do_not_contain_leakage(
    sample_processed_df: pd.DataFrame,
) -> None:
    _, feature_columns = build_modeling_dataset(sample_processed_df)

    for leakage_column in LEAKAGE_OR_EXCLUDED_COLUMNS:
        assert leakage_column not in feature_columns

    assert TARGET_COLUMN not in feature_columns


def test_temporal_train_test_split_produces_non_empty_sets(
    sample_processed_df: pd.DataFrame,
) -> None:
    modeling_df, _ = build_modeling_dataset(sample_processed_df)

    train_df, test_df, cutoff_timestamp = temporal_train_test_split(
        modeling_df=modeling_df,
        train_ratio=0.80,
    )

    assert not train_df.empty
    assert not test_df.empty
    assert cutoff_timestamp

    assert pd.to_datetime(train_df["timestamp"]).max() < pd.to_datetime(cutoff_timestamp)
    assert pd.to_datetime(test_df["timestamp"]).min() >= pd.to_datetime(cutoff_timestamp)


def test_preparation_report_contains_expected_keys(
    sample_processed_df: pd.DataFrame,
) -> None:
    modeling_df, feature_columns = build_modeling_dataset(sample_processed_df)

    train_df, test_df, cutoff_timestamp = temporal_train_test_split(
        modeling_df=modeling_df,
        train_ratio=0.80,
    )

    report = build_preparation_report(
        original_df=sample_processed_df,
        modeling_df=modeling_df,
        train_df=train_df,
        test_df=test_df,
        feature_columns=feature_columns,
        cutoff_timestamp=cutoff_timestamp,
    )

    expected_keys = [
        "input_rows",
        "modeling_rows",
        "train_rows",
        "test_rows",
        "target_column",
        "feature_count",
        "excluded_columns",
        "feature_columns",
    ]

    for key in expected_keys:
        assert key in report

    assert report["target_column"] == TARGET_COLUMN
    assert report["feature_count"] == len(feature_columns)