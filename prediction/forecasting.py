"""Forecast aggregation and Monte Carlo simulation."""

from __future__ import annotations

import numpy as np
import pandas as pd

from models.hybrid_model import HybridPriceModel, tensorflow_available
from prediction.ensemble import train_ensemble
from utils.config import FORECAST_DAYS, MODEL_CACHE_DIR


def institutional_forecast(ticker: str, df: pd.DataFrame, force_retrain: bool = False) -> dict[str, object]:
    last_close = float(df["Close"].iloc[-1])
    ensemble = train_ensemble(df)
    neural_price = None
    neural_path = None
    neural_error = None

    if tensorflow_available():
        try:
            model = HybridPriceModel(ticker, MODEL_CACHE_DIR)
            model.load_or_train(df, force=force_retrain)
            neural_price = model.predict_next(df)
            neural_path = model.recursive_forecast(df, FORECAST_DAYS)
        except Exception as exc:
            neural_error = str(exc)

    next_price = _blend(last_close, neural_price, ensemble["next_price"])
    forecast_path = _path(last_close, next_price, neural_path, FORECAST_DAYS)
    monte_carlo = monte_carlo_simulation(df, days=FORECAST_DAYS)
    confidence = _confidence(last_close, next_price, ensemble["spread"], monte_carlo)
    trend = "Bullish" if forecast_path[-1] > last_close * 1.01 else "Bearish" if forecast_path[-1] < last_close * 0.99 else "Neutral"

    return {
        "last_close": last_close,
        "next_price": next_price,
        "forecast_path": forecast_path,
        "trend": trend,
        "confidence": confidence,
        "monte_carlo": monte_carlo,
        "ensemble": ensemble,
        "neural_price": neural_price,
        "neural_error": neural_error,
    }


def monte_carlo_simulation(df: pd.DataFrame, days: int = 7, simulations: int = 800) -> dict[str, object]:
    returns = df["Close"].pct_change().dropna()
    mu = float(returns.tail(252).mean())
    sigma = float(returns.tail(252).std())
    last = float(df["Close"].iloc[-1])
    rng = np.random.default_rng(42)
    paths = np.zeros((simulations, days))
    for sim in range(simulations):
        price = last
        for day in range(days):
            shock = rng.normal(mu, sigma)
            price *= 1 + shock
            paths[sim, day] = price
    return {
        "mean": paths.mean(axis=0).tolist(),
        "lower": np.percentile(paths, 10, axis=0).tolist(),
        "upper": np.percentile(paths, 90, axis=0).tolist(),
        "terminal_gain_probability": float((paths[:, -1] > last).mean()),
    }


def _blend(last_close: float, neural: float | None, ensemble: float) -> float:
    if neural is None:
        return float(ensemble)
    neural = np.clip(neural, last_close * 0.75, last_close * 1.25)
    ensemble = np.clip(ensemble, last_close * 0.75, last_close * 1.25)
    return float(neural * 0.62 + ensemble * 0.38)


def _path(last_close: float, next_price: float, neural_path: list[float] | None, days: int) -> list[float]:
    if neural_path and len(neural_path) >= days:
        path = np.asarray(neural_path[:days], dtype=float)
        path = np.clip(path, last_close * 0.7, last_close * 1.3)
        path[0] = next_price
        return path.tolist()
    return np.linspace(next_price, next_price + (next_price - last_close) * 3, days).tolist()


def _confidence(last_close: float, next_price: float, spread: float, monte_carlo: dict[str, object]) -> float:
    expected_move = abs(next_price - last_close) / last_close
    uncertainty = min(spread / last_close, 0.2)
    mc_prob = abs(float(monte_carlo["terminal_gain_probability"]) - 0.5) * 2
    confidence = 0.45 + min(expected_move * 4, 0.25) + mc_prob * 0.2 - uncertainty
    return float(np.clip(confidence, 0.05, 0.94))
