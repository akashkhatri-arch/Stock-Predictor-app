"""Decision intelligence summaries for the dashboard."""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_decision_intelligence(
    df: pd.DataFrame,
    forecast: dict[str, object],
    probabilities: dict[str, float],
    recommendation: dict[str, object],
) -> dict[str, object]:
    """Create past-decision, strength, weakness, and reminder summaries."""
    return {
        "past_decisions": _past_decision_analysis(df),
        "strengths": _strengths(df, forecast, probabilities, recommendation),
        "weaknesses": _weaknesses(df, forecast, probabilities, recommendation),
        "reminders": _reminders(df, forecast),
    }


def _past_decision_analysis(df: pd.DataFrame, horizon: int = 5) -> dict[str, object]:
    frame = df.copy()
    frame["Decision"] = frame.apply(_historical_decision, axis=1)
    frame["ForwardReturn"] = frame["Close"].shift(-horizon) / frame["Close"] - 1
    frame = frame.dropna(subset=["ForwardReturn"])
    decisions = frame[frame["Decision"] != "Hold"].tail(35)

    if decisions.empty:
        return {
            "summary": "Not enough prior buy/sell signals to evaluate.",
            "win_rate": 0.0,
            "average_return": 0.0,
            "rows": [],
        }

    direction = np.where(decisions["Decision"].isin(["Buy", "Strong Buy"]), 1, -1)
    wins = (decisions["ForwardReturn"].to_numpy() * direction) > 0
    rows = []
    for index, row in decisions.tail(8).iterrows():
        rows.append({
            "date": index.date().isoformat(),
            "decision": row["Decision"],
            "rsi": float(row["RSI"]),
            "return": float(row["ForwardReturn"]),
            "result": "Win" if ((row["ForwardReturn"] > 0) == (row["Decision"] in ["Buy", "Strong Buy"])) else "Loss",
        })

    win_rate = float(wins.mean())
    average_return = float((decisions["ForwardReturn"].to_numpy() * direction).mean())
    summary = f"Last {len(decisions)} historical signals won {win_rate * 100:.1f}% with avg directional return {average_return * 100:.2f}%."
    return {
        "summary": summary,
        "win_rate": win_rate,
        "average_return": average_return,
        "rows": rows,
    }


def _historical_decision(row: pd.Series) -> str:
    score = 0.0
    score += 1.0 if row["EMA20"] > row["EMA50"] else -1.0
    score += 0.8 if row["MACD"] > row["MACDSignal"] else -0.8
    if row["RSI"] < 30:
        score += 1.0
    elif row["RSI"] > 70:
        score -= 1.0
    score += float(np.clip(row["TrendStrength"] / 4, -1, 1))

    if score >= 1.8:
        return "Strong Buy"
    if score >= 0.8:
        return "Buy"
    if score <= -1.8:
        return "Strong Sell"
    if score <= -0.8:
        return "Sell"
    return "Hold"


def _strengths(
    df: pd.DataFrame,
    forecast: dict[str, object],
    probabilities: dict[str, float],
    recommendation: dict[str, object],
) -> list[str]:
    latest = df.iloc[-1]
    strengths = []
    if latest["EMA20"] > latest["EMA50"]:
        strengths.append("EMA 20 is above EMA 50, showing a positive short-term trend.")
    if latest["MACD"] > latest["MACDSignal"]:
        strengths.append("MACD is above signal line, confirming upside momentum.")
    if 40 <= latest["RSI"] <= 65:
        strengths.append(f"RSI is balanced at {latest['RSI']:.1f}, leaving room for movement.")
    if forecast["forecast_path"][-1] > forecast["last_close"]:
        strengths.append("AI seven-day forecast points above the current close.")
    if probabilities["increase"] > probabilities["decrease"]:
        strengths.append("Historical similarity favors upside over downside.")
    if recommendation["recommendation"] in ["Buy", "Strong Buy"]:
        strengths.append(f"Composite model rating is {recommendation['recommendation']}.")
    return strengths[:5] or ["No major bullish strength detected right now."]


def _weaknesses(
    df: pd.DataFrame,
    forecast: dict[str, object],
    probabilities: dict[str, float],
    recommendation: dict[str, object],
) -> list[str]:
    latest = df.iloc[-1]
    weaknesses = []
    if latest["EMA20"] < latest["EMA50"]:
        weaknesses.append("EMA 20 is below EMA 50, showing short-term trend pressure.")
    if latest["MACD"] < latest["MACDSignal"]:
        weaknesses.append("MACD is below signal line, showing weak momentum.")
    if latest["RSI"] > 70:
        weaknesses.append(f"RSI is overbought at {latest['RSI']:.1f}; pullback risk is elevated.")
    if latest["RSI"] < 30:
        weaknesses.append(f"RSI is oversold at {latest['RSI']:.1f}; volatility risk is high.")
    if probabilities["decrease"] > probabilities["increase"]:
        weaknesses.append("Historical similarity leans toward downside outcomes.")
    if recommendation["risk_score"] > 65:
        weaknesses.append(f"Risk score is high at {recommendation['risk_score']:.0f}/100.")
    return weaknesses[:5] or ["No major bearish weakness detected right now."]


def _reminders(df: pd.DataFrame, forecast: dict[str, object]) -> list[str]:
    latest = df.iloc[-1]
    close = float(latest["Close"])
    rsi = float(latest["RSI"])
    ema20 = float(latest["EMA20"])
    ema50 = float(latest["EMA50"])
    trend = str(forecast["trend"])

    if rsi >= 70:
        rsi_text = f"RSI {rsi:.1f}: overbought. Avoid chasing without confirmation."
    elif rsi <= 30:
        rsi_text = f"RSI {rsi:.1f}: oversold. Watch for reversal confirmation."
    else:
        rsi_text = f"RSI {rsi:.1f}: neutral zone."

    price_text = f"Price ${close:,.2f}: {'above' if close >= ema20 else 'below'} EMA 20 (${ema20:,.2f})."
    trend_text = f"Trend {trend}: EMA stack is {'bullish' if ema20 >= ema50 else 'bearish'} versus EMA 50 (${ema50:,.2f})."
    return [rsi_text, price_text, trend_text]
