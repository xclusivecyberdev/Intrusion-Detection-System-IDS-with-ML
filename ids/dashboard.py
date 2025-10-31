"""Dash dashboard for visualising IDS alerts."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List

import pandas as pd
from dash import Dash, Input, Output, dash_table, dcc, html
import plotly.express as px

from .config import DashboardConfig


def load_alerts(alerts_path: Path) -> pd.DataFrame:
    records: List[dict] = []
    if alerts_path.exists():
        with alerts_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                record.setdefault("timestamp", datetime.utcnow().isoformat())
                records.append(record)
    if not records:
        return pd.DataFrame(columns=["timestamp", "anomaly_score"])  # type: ignore[arg-type]
    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def create_dashboard(config: DashboardConfig) -> Dash:
    app = Dash(__name__)
    app.title = "IDS Monitoring Dashboard"

    app.layout = html.Div(
        [
            html.H1("Network Intrusion Detection Dashboard"),
            dcc.Interval(id="refresh-interval", interval=config.update_interval * 1000, n_intervals=0),
            dcc.Graph(id="anomaly-trend"),
            dash_table.DataTable(
                id="alerts-table",
                columns=[
                    {"name": "Timestamp", "id": "timestamp"},
                    {"name": "Score", "id": "anomaly_score"},
                ],
                data=[],
                page_size=10,
                style_table={"height": "400px", "overflowY": "auto"},
            ),
        ]
    )

    @app.callback(
        Output("anomaly-trend", "figure"),
        Output("alerts-table", "data"),
        Input("refresh-interval", "n_intervals"),
    )
    def refresh_dashboard(_n: int):
        df = load_alerts(config.alerts_path)
        if df.empty:
            figure = px.line(title="Anomaly Score Over Time")
            return figure, []

        figure = px.line(df, x="timestamp", y="anomaly_score", title="Anomaly Score Over Time")
        figure.update_layout(yaxis_title="Anomaly Score", xaxis_title="Timestamp")
        latest = df.sort_values("timestamp", ascending=False).head(50)
        table_data = latest[["timestamp", "anomaly_score"]].to_dict("records")
        return figure, table_data

    return app


def run_dashboard(config: DashboardConfig) -> None:
    app = create_dashboard(config)
    app.run_server(host=config.host, port=config.port, debug=False)
