"""Deterministic demand forecasting primitives.

These functions operate on caller-supplied, ordered historical demand values.
They do not access tenant data or make external calls; API/agent callers must
load authorized data before invoking them.
"""
from __future__ import annotations

from math import isfinite, sqrt
from statistics import mean
from typing import Iterable


def _series(values: Iterable[float], minimum: int = 3) -> list[float]:
    result = [float(value) for value in values]
    if len(result) < minimum:
        raise ValueError(f"At least {minimum} historical observations are required")
    if any(not isfinite(value) or value < 0 for value in result):
        raise ValueError("Demand observations must be finite, non-negative numbers")
    return result


def moving_average(values: Iterable[float], horizon: int = 1, window: int = 3) -> dict:
    data = _series(values)
    if not 1 <= horizon <= 90 or not 1 <= window <= len(data):
        raise ValueError("horizon must be 1..90 and window must fit the history")
    estimate = mean(data[-window:])
    return {"method": "moving_average", "forecast": [round(estimate, 4)] * horizon,
            "observations": len(data), "window": window}


def weighted_moving_average(values: Iterable[float], horizon: int = 1,
                            weights: Iterable[float] | None = None) -> dict:
    data = _series(values)
    if not 1 <= horizon <= 90:
        raise ValueError("horizon must be between 1 and 90")
    selected = list(weights) if weights is not None else [1, 2, 3]
    if not selected or len(selected) > len(data):
        raise ValueError("weights must be non-empty and no longer than history")
    if any(not isfinite(float(w)) or float(w) <= 0 for w in selected):
        raise ValueError("weights must be finite positive numbers")
    recent = data[-len(selected):]
    estimate = sum(x * float(w) for x, w in zip(recent, selected)) / sum(selected)
    return {"method": "weighted_moving_average", "forecast": [round(estimate, 4)] * horizon,
            "observations": len(data), "weights": [float(w) for w in selected]}


def seasonal_naive(values: Iterable[float], horizon: int = 1,
                   season_length: int = 7) -> dict:
    data = _series(values)
    if not 1 <= horizon <= 90 or not 1 <= season_length <= len(data):
        raise ValueError("season_length must fit history; horizon must be 1..90")
    pattern = data[-season_length:]
    forecast = [round(pattern[i % season_length], 4) for i in range(horizon)]
    return {"method": "seasonal_naive", "forecast": forecast,
            "observations": len(data), "season_length": season_length}


def forecast_demand(values: Iterable[float], horizon: int = 7,
                    window: int = 7, season_length: int | None = None) -> dict:
    """Compare simple baselines and return the selected baseline transparently."""
    data = _series(values)
    candidates = [moving_average(data, horizon, min(window, len(data))),
                  weighted_moving_average(data, horizon)]
    if season_length is not None:
        candidates.append(seasonal_naive(data, horizon, season_length))
    # Baseline selection is deliberately explicit: seasonal naive is selected
    # only when requested; otherwise use the weighted recent-demand baseline.
    selected = candidates[-1] if season_length is not None else candidates[1]
    return {"selected": selected, "candidates": candidates,
            "selection_policy": "weighted recent average unless season_length is explicitly supplied",
            "limitations": ["baseline forecast; no external regressors or causal variables",
                            "forecast horizon repeats the baseline pattern; validate by backtesting"]}


def accuracy_metrics(actual: Iterable[float], predicted: Iterable[float]) -> dict:
    observed = _series(actual, minimum=1)
    estimates = [float(x) for x in predicted]
    if len(observed) != len(estimates) or not estimates:
        raise ValueError("actual and predicted must have the same non-zero length")
    if any(not isfinite(x) or x < 0 for x in estimates):
        raise ValueError("predictions must be finite and non-negative")
    errors = [p - a for a, p in zip(observed, estimates)]
    absolute = [abs(x) for x in errors]
    nonzero = [(abs(p - a) / a) for a, p in zip(observed, estimates) if a != 0]
    return {"observations": len(observed), "mae": round(mean(absolute), 4),
            "rmse": round(sqrt(mean(x * x for x in errors)), 4),
            "mape_percent": round(mean(nonzero) * 100, 4) if nonzero else None,
            "mape_excluded_zero_actuals": len(observed) - len(nonzero)}


def rolling_backtest(values: Iterable[float], minimum_train_size: int = 3,
                     window: int = 3) -> dict:
    data = _series(values)
    if minimum_train_size < 2 or minimum_train_size >= len(data):
        raise ValueError("minimum_train_size must be at least 2 and leave a test observation")
    if window < 1:
        raise ValueError("window must be positive")
    actual, predicted = [], []
    for index in range(minimum_train_size, len(data)):
        history = data[:index]
        actual.append(data[index])
        predicted.append(mean(history[-min(window, len(history)):]))
    return {"metrics": accuracy_metrics(actual, predicted),
            "method": "expanding-origin rolling backtest with moving-average baseline",
            "actual": actual, "predicted": [round(x, 4) for x in predicted]}
