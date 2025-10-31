# Network Intrusion Detection System (IDS) with Machine Learning

This project provides a complete, end-to-end network intrusion detection system implemented in Python. It combines offline model training on public datasets (such as KDD Cup 1999 or CIC-IDS 2017/2018) with real-time packet capture, alerting, and a monitoring dashboard.

## Features

- **Model Training** – Train either an unsupervised Isolation Forest or a supervised Random Forest model using scikit-learn.
- **Packet Capture** – Collect live network traffic via [Scapy](https://scapy.net/).
- **Feature Extraction** – Transform raw packets into ML-ready features.
- **Real-Time Detection** – Score packets as they arrive and raise alerts for suspicious activity.
- **Alerting** – Persist alerts to disk and stream them to the console or custom sinks.
- **Visualization Dashboard** – Dash/Plotly dashboard for tracking anomaly scores over time.

## Project Structure

```text
ids/
  alerts.py            # Alert logging helpers
  config.py            # Dataclasses for IDS configuration
  dashboard.py         # Dash application for visualisation
  data_processing.py   # Dataset loading and preprocessing utilities
  features.py          # Scapy-based packet feature extraction
  model.py             # Training and inference helpers
  monitoring.py        # Real-time traffic monitoring loop
scripts/
  train_ids_model.py        # CLI entry point for training
  run_realtime_monitor.py   # CLI entry point for monitoring live traffic
  run_dashboard.py          # CLI entry point for the dashboard
logs/
  alerts.jsonl (created at runtime)
models/
  ids_model.joblib (created after training)
```

## Getting Started

### 1. Install Dependencies

Create a Python 3.9+ virtual environment and install the required packages:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> **Note:** Packet capture with Scapy typically requires administrative privileges. On Linux/macOS you may need to run monitoring commands with `sudo`.

### 2. Prepare a Dataset

Download one of the supported intrusion detection datasets and export it to CSV format:

- [KDD Cup 1999](http://kdd.ics.uci.edu/databases/kddcup99/kddcup99.html)
- [NSL-KDD](https://www.unb.ca/cic/datasets/nsl.html)
- [CIC-IDS 2017/2018](https://www.unb.ca/cic/datasets/ids.html)

Clean or subset the dataset to include the feature columns you want to use during training. Common features for KDD-style datasets include:

```
duration, protocol_type, service, src_bytes, dst_bytes, flag, wrong_fragment,
urgent, hot, num_failed_logins, logged_in, num_compromised, root_shell,
```

Ensure the CSV contains a label column (e.g., `label`) with entries indicating whether the record is normal or malicious.

> **Feature Alignment:** The real-time monitor relies on the engineered features exposed by `ids/features.py` (`packet_length`, `src_port`, etc.). When curating an offline dataset, make sure the same set of columns is available (either by generating them from raw packet captures or by adapting the feature extractor/training script). This keeps the training data consistent with what the live monitor observes.

### 3. Train a Model

Run the training script, providing the dataset path and the list of feature columns. The script saves the trained model to `models/ids_model.joblib` and writes evaluation metrics to `models/ids_model.metrics.json`.

```bash
python scripts/train_ids_model.py /path/to/dataset.csv \
  --features duration protocol_type service src_bytes dst_bytes flag \
  --label label \
  --positive-label anomaly \
  --algorithm random_forest
```

Use `--algorithm isolation_forest` to train an unsupervised model instead. Additional options like `--test-size`, `--estimators`, and `--contamination` are available.

### 4. Review Training Metrics

After training, inspect `models/ids_model.metrics.json` for the confusion matrix, classification report, and ROC-AUC (for supervised models).

### 5. Monitor Live Traffic

Start the real-time monitor once a model is trained:

```bash
sudo python scripts/run_realtime_monitor.py --interface eth0 --alert-threshold 0.6
```

The monitor writes alerts to `logs/alerts.jsonl`. Tail this file or watch the console output to observe suspicious packets. Adjust the interface name and alert threshold to suit your environment.

### 6. Launch the Dashboard

Run the Dash dashboard in a separate terminal to visualise alert activity:

```bash
python scripts/run_dashboard.py --host 0.0.0.0 --port 8050
```

Open your browser at `http://localhost:8050` to see anomaly scores plotted over time and the most recent alerts listed in a table.

## Deployment Notes

- **Production Environments:** Consider running the monitor as a systemd service or Docker container. Ensure the process has the necessary packet capture capabilities (e.g., `CAP_NET_RAW`).
- **Model Updates:** Re-train the model periodically as traffic patterns evolve. The training script overwrites the previous model; archive old versions if needed.
- **Security:** Restrict dashboard access and secure the host. Treat alert logs as sensitive data.

## Contributing

Feel free to open issues or submit pull requests to enhance feature extraction, integrate additional algorithms, or improve the dashboard experience.

## License

This project is provided as-is for educational and research purposes. Review the licenses of third-party datasets before use.
