"""Alerting helpers for the IDS."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Iterable, Protocol

logger = logging.getLogger(__name__)


class AlertSink(Protocol):
    def write(self, message: str) -> None:
        ...


class AlertManager:
    """Dispatch alerts to the console and to persistent storage."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def dispatch(self, alert: dict, sinks: Iterable[AlertSink] | None = None) -> None:
        sinks = sinks or []
        payload = json.dumps(alert)
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(payload + "\n")
        logger.warning("ALERT: %s", payload)
        for sink in sinks:
            sink.write(payload + "\n")
