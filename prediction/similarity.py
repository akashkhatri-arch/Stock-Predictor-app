"""Historical similarity search for recent price action."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from prediction.patterns import normalized_shape


def find_similar_patterns(df: pd.DataFrame, window: int = 60, horizon: int = 7, top_n: int = 10) -> tuple[pd.DataFrame, dict[str, float]]:
    close = df["Close"].dropna()
    current = normalized_shape(close, window).reshape(1, -1)
    rows = []
    max_start = len(close) - window - horizon - 1
    for start in range(0, max_start):
        segment = close.iloc[start:start + window]
        after = close.iloc[start + window:start + window + horizon]
        before_last = segment.iloc[-1]
        after_last = after.iloc[-1]
        move = (after_last - before_last) / before_last
        score = float(cosine_similarity(current, normalized_shape(segment, window).reshape(1, -1))[0, 0])
        rows.append({
            "Start": segment.index[0].date().isoformat(),
            "End": segment.index[-1].date().isoformat(),
            "Similarity": score,
            "Next7DReturn": move,
            "Outcome": _classify_move(move),
        })
    result = pd.DataFrame(rows).sort_values("Similarity", ascending=False).head(top_n)
    probabilities = _probabilities(result)
    return result.reset_index(drop=True), probabilities


def _classify_move(move: float) -> str:
    if move > 0.015:
        return "Price Increase"
    if move < -0.015:
        return "Price Decrease"
    return "Sideways Movement"


def _probabilities(result: pd.DataFrame) -> dict[str, float]:
    if result.empty:
        return {"increase": 0.33, "decrease": 0.33, "sideways": 0.34}
    weighted = result.copy()
    weighted["Weight"] = np.clip(weighted["Similarity"], 0, 1)
    total = weighted["Weight"].sum()
    if total <= 0:
        return {"increase": 0.33, "decrease": 0.33, "sideways": 0.34}
    probs = {
        "increase": weighted.loc[weighted["Outcome"] == "Price Increase", "Weight"].sum() / total,
        "decrease": weighted.loc[weighted["Outcome"] == "Price Decrease", "Weight"].sum() / total,
        "sideways": weighted.loc[weighted["Outcome"] == "Sideways Movement", "Weight"].sum() / total,
    }
    return {key: float(value) for key, value in probs.items()}
