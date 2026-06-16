"""
MSPR 2 MECHA - Shared pytest fixtures

These fixtures create a small but realistic in-memory dataset for tests.

The tests do not need to read the large CSV files from disk.
They generate a smaller dataset directly with the project functions.
"""

from __future__ import annotations

from typing import List, Tuple

import pandas as pd
import pytest

from ai.src.generate_ai_dataset import (
    add_features_and_labels,
    clean_raw_dataset,
    generate_raw_dataset,
)
from ai.src.prepare_dataset import (
    build_modeling_dataset,
    temporal_train_test_split,
)


@pytest.fixture(scope="session")
def sample_processed_df() -> pd.DataFrame:
    """
    Build a small processed MECHA dataset.

    We use 14 days and 60-minute frequency.
    This keeps the test fast while preserving the degradation scenarios.
    """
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

    return processed_df


@pytest.fixture(scope="session")
def sample_modeling_data(
    sample_processed_df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[str]]:
    """
    Build train/test data and feature list from the sample processed dataset.
    """
    modeling_df, feature_columns = build_modeling_dataset(sample_processed_df)

    train_df, test_df, _ = temporal_train_test_split(
        modeling_df=modeling_df,
        train_ratio=0.80,
    )

    return train_df, test_df, feature_columns