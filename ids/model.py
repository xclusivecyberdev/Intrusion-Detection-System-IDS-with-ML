"""Model training, persistence, and inference helpers."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .config import DatasetConfig, ModelConfig, DEFAULT_MODEL_PATH
from .data_processing import build_preprocessing_pipeline, load_dataset, split_features_labels


class IDSModel:
    """Wrapper around a scikit-learn pipeline used for inference."""

    def __init__(self, pipeline: Pipeline, algorithm: str, positive_label) -> None:
        self.pipeline = pipeline
        self.algorithm = algorithm
        self.positive_label = positive_label

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if hasattr(self.pipeline, "predict_proba"):
            proba = self.pipeline.predict_proba(X)
            estimator = getattr(self.pipeline, "named_steps", {}).get(
                "estimator", self.pipeline
            )
            classes = list(getattr(estimator, "classes_", []))
            if classes and self.positive_label in classes:
                positive_idx = classes.index(self.positive_label)
            else:
                positive_idx = -1
            anomaly = proba[:, positive_idx]
            normal = 1.0 - anomaly
            return np.vstack([normal, anomaly]).T
        scores = self.pipeline.decision_function(X)
        # Normalize anomaly scores to the range [0, 1]
        min_score, max_score = scores.min(), scores.max()
        if min_score == max_score:
            return np.zeros((len(scores), 2))
        normalized = (scores - min_score) / (max_score - min_score)
        return np.vstack([1 - normalized, normalized]).T

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self.pipeline.predict(X)

    def save(self, model_path: Path = DEFAULT_MODEL_PATH) -> None:
        model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "pipeline": self.pipeline,
                "algorithm": self.algorithm,
                "positive_label": self.positive_label,
            },
            model_path,
        )

    @classmethod
    def load(cls, model_path: Path = DEFAULT_MODEL_PATH) -> "IDSModel":
        bundle = joblib.load(model_path)
        return cls(
            pipeline=bundle["pipeline"],
            algorithm=bundle["algorithm"],
            positive_label=bundle.get("positive_label", "anomaly"),
        )


class ModelTrainer:
    """High level utility to train an IDS model on tabular data."""

    def __init__(self, dataset_cfg: DatasetConfig, model_cfg: ModelConfig) -> None:
        self.dataset_cfg = dataset_cfg
        self.model_cfg = model_cfg

    def _load_and_split(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        columns = list(self.dataset_cfg.feature_columns) + [self.dataset_cfg.label_column]
        df = load_dataset(self.dataset_cfg.csv_path, columns=columns)
        X, y = split_features_labels(
            df, self.dataset_cfg.feature_columns, self.dataset_cfg.label_column
        )

        stratify = y if self.model_cfg.algorithm != "isolation_forest" else None
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=self.model_cfg.test_size,
            random_state=self.model_cfg.random_state,
            stratify=stratify,
        )
        return X_train, X_test, y_train, y_test

    def _build_pipeline(self, X: pd.DataFrame) -> Pipeline:
        preprocessing = build_preprocessing_pipeline(X)

        if self.model_cfg.algorithm == "random_forest":
            estimator = RandomForestClassifier(
                n_estimators=self.model_cfg.n_estimators,
                random_state=self.model_cfg.random_state,
                class_weight="balanced",
                n_jobs=-1,
            )
        elif self.model_cfg.algorithm == "isolation_forest":
            estimator = IsolationForest(
                n_estimators=self.model_cfg.n_estimators,
                contamination=self.model_cfg.contamination,
                random_state=self.model_cfg.random_state,
                n_jobs=-1,
            )
        else:
            raise ValueError(
                "Unsupported algorithm. Choose from 'random_forest' or 'isolation_forest'."
            )

        return Pipeline(steps=[("preprocess", preprocessing), ("estimator", estimator)])

    def train(self) -> Dict:
        X_train, X_test, y_train, y_test = self._load_and_split()
        pipeline = self._build_pipeline(X_train)

        if self.model_cfg.algorithm == "isolation_forest":
            normal_mask = y_train != self.dataset_cfg.positive_label
            pipeline.fit(X_train[normal_mask])
            predictions = pipeline.predict(X_test)
            normal_labels = y_train[normal_mask].unique()
            fallback_normal = "normal"
            normal_label = normal_labels[0] if len(normal_labels) else fallback_normal
            predictions = np.where(
                predictions == -1, self.dataset_cfg.positive_label, normal_label
            )
            metrics = {
                "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
                "classification_report": classification_report(
                    y_test, predictions, output_dict=True
                ),
            }
        else:
            pipeline.fit(X_train, y_train)
            predictions = pipeline.predict(X_test)
            proba = pipeline.predict_proba(X_test)[:, 1]
            metrics = {
                "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
                "classification_report": classification_report(
                    y_test, predictions, output_dict=True
                ),
                "roc_auc": float(roc_auc_score(
                    (y_test == self.dataset_cfg.positive_label).astype(int), proba
                )),
            }

        model = IDSModel(
            pipeline=pipeline,
            algorithm=self.model_cfg.algorithm,
            positive_label=self.dataset_cfg.positive_label,
        )
        model.save(DEFAULT_MODEL_PATH)

        metrics_path = DEFAULT_MODEL_PATH.with_suffix(".metrics.json")
        metrics_path.write_text(json.dumps(metrics, indent=2))

        training_summary = {
            "model_path": str(DEFAULT_MODEL_PATH.resolve()),
            "metrics_path": str(metrics_path.resolve()),
            "algorithm": self.model_cfg.algorithm,
            "model_config": asdict(self.model_cfg),
            "dataset": asdict(self.dataset_cfg),
        }
        return training_summary


def load_model(model_path: Path = DEFAULT_MODEL_PATH) -> IDSModel:
    return IDSModel.load(model_path)
