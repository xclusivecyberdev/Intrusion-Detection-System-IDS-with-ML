"""Script to launch the real-time IDS monitor."""
from __future__ import annotations

import argparse
import logging

from pathlib import Path

from ids.config import MonitorConfig
from ids.monitoring import RealTimeMonitor


logging.basicConfig(level=logging.INFO)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the IDS real-time monitor")
    parser.add_argument("--interface", default="eth0")
    parser.add_argument("--sniff-filter", default=None)
    parser.add_argument("--capture-count", type=int, default=None)
    parser.add_argument("--alert-threshold", type=float, default=0.5)
    parser.add_argument("--log-path", default="logs/alerts.jsonl")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = MonitorConfig(
        interface=args.interface,
        sniff_filter=args.sniff_filter,
        capture_count=args.capture_count,
        alert_threshold=args.alert_threshold,
        log_path=Path(args.log_path),
    )

    monitor = RealTimeMonitor(config)
    monitor.run_forever()


if __name__ == "__main__":
    main()
