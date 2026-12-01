"""Backtesting utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

FEATURES = ["Close", "Volume", "EMA20", "EMA50", "RSI", "MACD", "MACDSignal", "BBUpper", "BBLower", "ATR", "TrendStrength"]


def run_backtest(df: pd.DataFrame, initial_cash: float = 10_000.0) -> dict[str, object]:
    frame = df[FEATURES].copy()
    frame["Target"] = df["Close"].shift(-1)
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    if len(frame) < 180:
        raise RuntimeError("At least 180 indicator rows are required for backtesting.")

    split_index = int(len(frame) * 0.72)
    train = frame.iloc[:split_index]
    test = frame.iloc[split_index:]
    model = RandomForestRegressor(n_estimators=120, random_state=7, min_samples_leaf=4)
    model.fit(train[FEATURES], train["Target"])
    predictions = model.predict(test[FEATURES])
    actual = test["Target"].to_numpy()
    current = test["Close"].to_numpy()
    predicted_direction = predictions > current
    actual_direction = actual > current
    wins = predicted_direction == actual_direction

    cash = initial_cash
    shares = 0.0
    equity_curve = []
    for price, bullish in zip(current, predicted_direction):
        if bullish and cash > 0:
            shares = cash / price
            cash = 0.0
        elif not bullish and shares > 0:
            cash = shares * price
            shares = 0.0
        equity_curve.append(cash + shares * price)
    final_equity = cash + shares * current[-1]

    return {
        "win_rate": float(wins.mean()),
        "profit_loss": float(final_equity - initial_cash),
        "profit_loss_pct": float((final_equity - initial_cash) / initial_cash),
        "mae": float(mean_absolute_error(actual, predictions)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predictions))),
        "directional_accuracy": float(wins.mean()),
        "trades": int(np.count_nonzero(np.diff(predicted_direction.astype(int)))),
        "equity_curve": equity_curve,
    }
