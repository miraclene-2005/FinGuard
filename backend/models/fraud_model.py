"""Isolation Forest Anomaly Detection Model for Transaction Risk (Agent 3).

Detects outlier transaction behavior based on velocity count, volume, and time gap.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

# Baseline normal transaction profiles
_TRAINING_DATA = np.array([
    [1, 500, 60],
    [2, 1000, 120],
    [2, 1500, 180],
    [3, 2000, 300],
    [1, 800, 90],
    [2, 1200, 150],
    [3, 2500, 250],
    [2, 900, 100],
    [1, 600, 80],
    [1, 150, 45],
    [2, 3500, 180],
    [3, 5000, 240],
])

_anomaly_model = IsolationForest(contamination=0.1, random_state=42)
_anomaly_model.fit(_TRAINING_DATA)


def detect_anomaly(transaction_count: int, total_amount: float, average_time_gap: float) -> str:
    """Classify whether the transaction telemetry is an ANOMALY or NORMAL."""
    try:
        sample = np.array([[float(transaction_count), float(total_amount), float(average_time_gap)]])
        prediction = _anomaly_model.predict(sample)[0]
        return "ANOMALY" if prediction == -1 else "NORMAL"
    except Exception:
        # Fallback heuristic if numpy fails
        if transaction_count >= 5 or total_amount >= 50000 or average_time_gap < 30:
            return "ANOMALY"
        return "NORMAL"


def get_anomaly_score(transaction_count: int, total_amount: float, average_time_gap: float) -> float:
    """Return raw decision function score (lower is more anomalous)."""
    try:
        sample = np.array([[float(transaction_count), float(total_amount), float(average_time_gap)]])
        # Decision function: negative values indicate outliers
        score = _anomaly_model.decision_function(sample)[0]
        # Normalize roughly to 0-1 (higher = more anomalous)
        normalized = max(0.0, min(1.0, float(0.5 - (score * 2.0))))
        return round(normalized, 3)
    except Exception:
        return 0.5 if detect_anomaly(transaction_count, total_amount, average_time_gap) == "ANOMALY" else 0.1
