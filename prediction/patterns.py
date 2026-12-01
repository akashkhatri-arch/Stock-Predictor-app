"""Rule-based chart pattern detection and pattern embeddings."""

from __future__ import annotations

import numpy as np
import pandas as pd


def normalized_shape(close: pd.Series, length: int = 60) -> np.ndarray:
    values = close.tail(length).to_numpy(dtype=float)
    if len(values) < length:
        values = np.pad(values, (length - len(values), 0), mode="edge")
    std = values.std()
    if std == 0:
        return np.zeros_like(values)
    return (values - values.mean()) / std


def detect_patterns(df: pd.DataFrame) -> dict[str, bool]:
    close = df["Close"].tail(120)
    highs = df["High"].tail(120)
    lows = df["Low"].tail(120)
    shape = normalized_shape(close, min(60, len(close)))
    return {
        "Head and Shoulders": _head_and_shoulders(close),
        "Double Top": _double_extreme(highs, mode="top"),
        "Double Bottom": _double_extreme(lows, mode="bottom"),
        "Ascending Triangle": _ascending_triangle(highs, lows),
        "Descending Triangle": _descending_triangle(highs, lows),
        "Bull Flag": _flag(shape, bullish=True),
        "Bear Flag": _flag(shape, bullish=False),
    }


def pattern_embedding(df: pd.DataFrame) -> np.ndarray:
    close = normalized_shape(df["Close"], 60)
    returns = df["Close"].pct_change().tail(60).fillna(0).to_numpy()
    volatility = pd.Series(returns).rolling(10).std().fillna(0).to_numpy()
    return np.concatenate([close, returns, volatility])


def _local_extrema(series: pd.Series, order: int = 5) -> tuple[np.ndarray, np.ndarray]:
    values = series.to_numpy()
    maxima = []
    minima = []
    for index in range(order, len(values) - order):
        window = values[index - order:index + order + 1]
        center = values[index]
        if center == window.max() and np.count_nonzero(window == center) == 1:
            maxima.append(index)
        if center == window.min() and np.count_nonzero(window == center) == 1:
            minima.append(index)
    maxima = np.asarray(maxima, dtype=int)
    minima = np.asarray(minima, dtype=int)
    return maxima, minima


def _head_and_shoulders(close: pd.Series) -> bool:
    maxima, _ = _local_extrema(close, order=4)
    if len(maxima) < 3:
        return False
    peaks = close.iloc[maxima].tail(3).to_numpy()
    left, head, right = peaks
    shoulder_similarity = abs(left - right) / max(head, 1)
    return head > left and head > right and shoulder_similarity < 0.08


def _double_extreme(series: pd.Series, mode: str) -> bool:
    maxima, minima = _local_extrema(series, order=5)
    points = maxima if mode == "top" else minima
    if len(points) < 2:
        return False
    values = series.iloc[points].tail(2).to_numpy()
    similarity = abs(values[0] - values[1]) / max(abs(values.mean()), 1)
    separation = points[-1] - points[-2]
    return similarity < 0.035 and separation >= 10


def _ascending_triangle(highs: pd.Series, lows: pd.Series) -> bool:
    recent_highs = highs.tail(45)
    recent_lows = lows.tail(45)
    high_flat = recent_highs.max() - recent_highs.quantile(0.85) < recent_highs.mean() * 0.025
    low_slope = np.polyfit(np.arange(len(recent_lows)), recent_lows.to_numpy(), 1)[0]
    return bool(high_flat and low_slope > 0)


def _descending_triangle(highs: pd.Series, lows: pd.Series) -> bool:
    recent_highs = highs.tail(45)
    recent_lows = lows.tail(45)
    low_flat = recent_lows.quantile(0.15) - recent_lows.min() < recent_lows.mean() * 0.025
    high_slope = np.polyfit(np.arange(len(recent_highs)), recent_highs.to_numpy(), 1)[0]
    return bool(low_flat and high_slope < 0)


def _flag(shape: np.ndarray, bullish: bool) -> bool:
    if len(shape) < 40:
        return False
    impulse = shape[-40:-25]
    channel = shape[-25:]
    impulse_change = impulse[-1] - impulse[0]
    channel_slope = np.polyfit(np.arange(len(channel)), channel, 1)[0]
    if bullish:
        return impulse_change > 1.0 and -0.08 < channel_slope < 0.03
    return impulse_change < -1.0 and -0.03 < channel_slope < 0.08
