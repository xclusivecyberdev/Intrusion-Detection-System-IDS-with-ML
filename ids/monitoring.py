"""Real-time traffic monitoring utilities."""
from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

import pandas as pd
from scapy.all import sniff  # type: ignore

from .alerts import AlertManager
from .config import MonitorConfig
from .features import PacketFeatureExtractor
from .model import IDSModel, load_model

logger = logging.getLogger(__name__)


@dataclass
class MonitorStats:
    packets_processed: int = 0
    anomalies_detected: int = 0
    last_prediction: Optional[float] = None


class RealTimeMonitor:
    """Capture live traffic and score packets using a trained model."""

    def __init__(
        self,
        config: MonitorConfig,
        model_loader: Callable[[], IDSModel] = load_model,
        alert_manager: Optional[AlertManager] = None,
    ) -> None:
        self.config = config
        self.model_loader = model_loader
        self.alert_manager = alert_manager or AlertManager(config.log_path)
        self.extractor = PacketFeatureExtractor()
        self.model = self.model_loader()
        self.stats = MonitorStats()
        self._stop_event = threading.Event()

    def start(self) -> None:
        logger.info("Starting real-time network monitor on interface %s", self.config.interface)
        sniff(
            iface=self.config.interface,
            prn=self._process_packet,
            filter=self.config.sniff_filter,
            count=self.config.capture_count,
            store=False,
            stop_filter=lambda _: self._stop_event.is_set(),
        )

    def stop(self) -> None:
        logger.info("Stopping real-time monitor.")
        self._stop_event.set()

    def _score_features(self, features: pd.DataFrame) -> float:
        probabilities = self.model.predict_proba(features)[0]
        anomaly_score = float(probabilities[-1])
        self.stats.last_prediction = anomaly_score
        return anomaly_score

    def _process_packet(self, packet) -> None:
        try:
            features = self.extractor.transform_packet(packet)
            feature_df = pd.DataFrame([features])
            anomaly_score = self._score_features(feature_df)
            self.stats.packets_processed += 1

            if anomaly_score >= self.config.alert_threshold:
                self.stats.anomalies_detected += 1
                alert = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "anomaly_score": anomaly_score,
                    "features": features,
                }
                self.alert_manager.dispatch(alert)
        except Exception as exc:  # pragma: no cover - monitoring should not crash
            logger.exception("Failed to process packet: %s", exc)

    def run_forever(self) -> None:
        try:
            self.start()
        except KeyboardInterrupt:
            self.stop()

    def get_stats(self) -> MonitorStats:
        return self.stats


class FileTailer(threading.Thread):
    """Utility thread that watches an alert log and emits updates."""

    def __init__(self, log_path: Path, callback: Callable[[dict], None], interval: float = 1.0):
        super().__init__(daemon=True)
        self.log_path = log_path
        self.callback = callback
        self.interval = interval
        self._stopped = threading.Event()
        self._cursor = 0

    def run(self) -> None:
        while not self._stopped.is_set():
            if self.log_path.exists():
                with self.log_path.open("r", encoding="utf-8") as handle:
                    handle.seek(self._cursor)
                    for line in handle:
                        try:
                            event = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        self.callback(event)
                    self._cursor = handle.tell()
            time.sleep(self.interval)

    def stop(self) -> None:
        self._stopped.set()
