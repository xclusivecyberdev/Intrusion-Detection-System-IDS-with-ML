"""CLI script to train the intrusion detection model."""
from __future__ import annotations

import argparse
from pathlib import Path

from ids.config import DatasetConfig, ModelConfig
from ids.model import ModelTrainer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a network IDS model")
    parser.add_argument("dataset", type=Path, help="Path to the training dataset (CSV)")
    parser.add_argument(
        "--features",
        nargs="+",
        required=True,
        help="Feature column names used during training",
    )
    parser.add_argument(
        "--label",
        default="label",
        help="Column containing the ground truth labels",
    )
    parser.add_argument(
        "--positive-label",
        default="anomaly",
        help="Value that represents an attack/anomaly in the label column",
    )
    parser.add_argument(
        "--algorithm",
        choices=["isolation_forest", "random_forest"],
        default="isolation_forest",
    )
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--estimators", type=int, default=200)
    parser.add_argument("--contamination", type=float, default=0.05)
    parser.add_argument("--random-state", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset_cfg = DatasetConfig(
        csv_path=args.dataset,
        feature_columns=[col.lower() for col in args.features],
        label_column=args.label.lower(),
        positive_label=args.positive_label,
    )
    model_cfg = ModelConfig(
        algorithm=args.algorithm,
        test_size=args.test_size,
        n_estimators=args.estimators,
        contamination=args.contamination,
        random_state=args.random_state,
    )

    trainer = ModelTrainer(dataset_cfg, model_cfg)
    summary = trainer.train()
    print("Model training complete. Summary:")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
