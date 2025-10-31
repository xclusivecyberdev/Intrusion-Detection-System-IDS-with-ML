"""Configuration settings for the IDS project."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List


@dataclass
class DatasetConfig:
    """Configuration describing how to locate and parse a dataset."""

    csv_path: Path
    feature_columns: List[str]
    label_column: str = "label"
    positive_label: str | int = "anomaly"


@dataclass
class ModelConfig:
    """Configuration for training and persisting a model."""

    algorithm: str = "isolation_forest"
    model_dir: Path = Path("models")
    random_state: int = 42
    test_size: float = 0.2
    n_estimators: int = 200
    contamination: float | None = 0.05


@dataclass
class MonitorConfig:
    """Configuration for the real-time monitor."""

    interface: str = "eth0"
    sniff_filter: str | None = None
    capture_count: int | None = None
    log_path: Path = Path("logs/alerts.jsonl")
    alert_threshold: float = 0.5


@dataclass
class DashboardConfig:
    """Configuration for the dashboard server."""

    host: str = "0.0.0.0"
    port: int = 8050
    update_interval: float = 5.0
    alerts_path: Path = Path("logs/alerts.jsonl")


@dataclass
class AppConfig:
    """Top level configuration used throughout the project."""

    dataset: DatasetConfig
    model: ModelConfig = field(default_factory=ModelConfig)
    monitor: MonitorConfig = field(default_factory=MonitorConfig)
    dashboard: DashboardConfig = field(default_factory=DashboardConfig)


DEFAULT_MODEL_PATH = Path("models/ids_model.joblib")
