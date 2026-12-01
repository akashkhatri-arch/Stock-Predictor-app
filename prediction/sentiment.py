"""Simple financial news sentiment analysis."""

from __future__ import annotations

import logging
import re

import yfinance as yf

LOGGER = logging.getLogger(__name__)

POSITIVE = {
    "beat", "beats", "growth", "upgrade", "bullish", "surge", "record", "profit",
    "strong", "outperform", "buy", "rally", "innovation", "expands", "raises",
}
NEGATIVE = {
    "miss", "misses", "downgrade", "bearish", "fall", "falls", "lawsuit", "weak",
    "sell", "cut", "cuts", "probe", "risk", "loss", "decline", "slump",
}


def analyze_news_sentiment(ticker: str) -> dict[str, object]:
    """Fetch recent headlines and return a lightweight lexicon score."""
    try:
        news = yf.Ticker(ticker).news or []
    except Exception as exc:
        LOGGER.warning("News fetch failed for %s: %s", ticker, exc)
        news = []

    headlines = []
    scores = []
    for item in news[:12]:
        title = item.get("title") or item.get("content", {}).get("title", "")
        if not title:
            continue
        headlines.append(title)
        tokens = set(re.findall(r"[a-zA-Z]+", title.lower()))
        pos = len(tokens & POSITIVE)
        neg = len(tokens & NEGATIVE)
        scores.append((pos - neg) / max(pos + neg, 1))

    if not scores:
        score = 0.0
    else:
        score = sum(scores) / len(scores)
    label = "Bullish" if score > 0.15 else "Bearish" if score < -0.15 else "Neutral"
    return {"score": float(score), "label": label, "headlines": headlines}
