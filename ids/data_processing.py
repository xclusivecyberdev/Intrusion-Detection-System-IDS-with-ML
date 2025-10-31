"""Utilities for loading and preprocessing intrusion detection datasets."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def load_dataset(csv_path: Path, columns: Iterable[str] | None = None) -> pd.DataFrame:
    """Load a dataset from ``csv_path``.

    Parameters
    ----------
    csv_path:
        Path to the CSV file.
    columns:
        Optional subset of columns to load.
    """

    df = pd.read_csv(csv_path, usecols=columns)
    df.columns = [col.strip().lower() for col in df.columns]
    return df


def split_features_labels(
    df: pd.DataFrame,
    feature_columns: Iterable[str],
    label_column: str,
) -> Tuple[pd.DataFrame, pd.Series]:
    """Split a dataframe into features and labels."""

    X = df.loc[:, feature_columns]
    y = df[label_column]
    return X, y


def build_preprocessing_pipeline(X: pd.DataFrame) -> ColumnTransformer:
    """Build a preprocessing pipeline for mixed-type data."""

    categorical_cols = [col for col in X.columns if X[col].dtype == "object"]
    numeric_cols = [col for col in X.columns if col not in categorical_cols]

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "onehot",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ),
        ]
    )

    transformer = ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_cols),
            ("categorical", categorical_pipeline, categorical_cols),
        ]
    )

    return transformer


def compute_class_weights(y: Iterable) -> dict:
    """Compute balanced class weights for imbalanced classification tasks."""

    values, counts = np.unique(list(y), return_counts=True)
    total = counts.sum()
    weights = {value: total / (len(values) * count) for value, count in zip(values, counts)}
    return weights
