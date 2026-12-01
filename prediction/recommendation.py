"""Recommendation scoring."""

from __future__ import annotations

import numpy as np
import pandas as pd


def generate_recommendation(
    df: pd.DataFrame,
    forecast: dict[str, object],
    similarity_probs: dict[str, float],
    sentiment: dict[str, object],
) -> dict[str, object]:
    latest = df.iloc[-1]
    last_close = float(forecast["last_close"])
    next_price = float(forecast["next_price"])
    score = 0.0

    expected_return = (next_price - last_close) / last_close
    score += np.clip(expected_return * 18, -2.0, 2.0)
    score += (float(latest["MACD"]) > float(latest["MACDSignal"])) * 0.8 - 0.4
    score += _rsi_component(float(latest["RSI"]))
    score += np.clip(float(latest["TrendStrength"]) / 4, -1, 1)
    score += (similarity_probs["increase"] - similarity_probs["decrease"]) * 1.4
    score += float(sentiment["score"]) * 0.9
    score *= float(forecast["confidence"])

    recommendation = _label(score)
    risk = _risk_score(df, forecast, sentiment)
    why = _why_action(latest, expected_return, similarity_probs, sentiment, recommendation, risk)
    return {
        "score": float(score),
        "recommendation": recommendation,
        "why_action": why,
        "risk_score": risk,
        "market_sentiment": sentiment["label"],
    }


def _rsi_component(value: float) -> float:
    if value < 30:
        return 0.9
    if value > 70:
        return -0.9
    if 45 <= value <= 60:
        return 0.25
    return 0.0


def _label(score: float) -> str:
    if score >= 1.45:
        return "Strong Buy"
    if score >= 0.45:
        return "Buy"
    if score <= -1.45:
        return "Strong Sell"
    if score <= -0.45:
        return "Sell"
    return "Hold"


def _why_action(
    latest: pd.Series,
    expected_return: float,
    similarity_probs: dict[str, float],
    sentiment: dict[str, object],
    recommendation: str,
    risk: float,
) -> str:
    reasons = []
    action = "buy" if recommendation in ["Buy", "Strong Buy"] else "sell" if recommendation in ["Sell", "Strong Sell"] else "hold"

    if expected_return > 0.01:
        reasons.append(f"AI expects +{expected_return * 100:.1f}%")
    elif expected_return < -0.01:
        reasons.append(f"AI expects {expected_return * 100:.1f}%")

    if float(latest["MACD"]) > float(latest["MACDSignal"]):
        reasons.append("MACD bullish")
    else:
        reasons.append("MACD weak")

    rsi = float(latest["RSI"])
    if rsi > 70:
        reasons.append(f"RSI overbought {rsi:.0f}")
    elif rsi < 30:
        reasons.append(f"RSI oversold {rsi:.0f}")
    else:
        reasons.append(f"RSI neutral {rsi:.0f}")

    if similarity_probs["increase"] > similarity_probs["decrease"]:
        reasons.append("history favors upside")
    elif similarity_probs["decrease"] > similarity_probs["increase"]:
        reasons.append("history favors downside")

    if sentiment["label"] != "Neutral":
        reasons.append(f"news {str(sentiment['label']).lower()}")
    if risk > 70:
        reasons.append("high risk")

    return f"Why {action}: " + "; ".join(reasons[:4])


def _risk_score(df: pd.DataFrame, forecast: dict[str, object], sentiment: dict[str, object]) -> float:
    volatility = float(df["Close"].pct_change().tail(60).std() * np.sqrt(252))
    interval_width = (
        float(forecast["monte_carlo"]["upper"][-1]) - float(forecast["monte_carlo"]["lower"][-1])
    ) / float(forecast["last_close"])
    sentiment_penalty = max(0.0, -float(sentiment["score"])) * 15
    risk = volatility * 45 + interval_width * 35 + sentiment_penalty
    return float(np.clip(risk, 0, 100))
