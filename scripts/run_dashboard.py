"""Launch the Dash dashboard for monitoring alerts."""
from __future__ import annotations

import argparse
from pathlib import Path

from ids.config import DashboardConfig
from ids.dashboard import run_dashboard


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the IDS dashboard")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8050)
    parser.add_argument("--update-interval", type=float, default=5.0)
    parser.add_argument("--alerts-path", default="logs/alerts.jsonl")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = DashboardConfig(
        host=args.host,
        port=args.port,
        update_interval=args.update_interval,
        alerts_path=Path(args.alerts_path),
    )
    run_dashboard(config)


if __name__ == "__main__":
    main()
