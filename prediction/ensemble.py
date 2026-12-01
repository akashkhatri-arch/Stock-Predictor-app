"""Classical model ensemble used beside the neural forecaster."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["Close", "Volume", "EMA20", "EMA50", "RSI", "MACD", "MACDSignal", "BBUpper", "BBLower", "ATR", "TrendStrength"]


def train_ensemble(df: pd.DataFrame) -> dict[str, object]:
    frame = df[FEATURES].copy()
    frame["Target"] = df["Close"].shift(-1)
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    if len(frame) < 100:
        raise RuntimeError("Not enough data for ensemble training.")
    x_values = frame[FEATURES]
    y_values = frame["Target"]
    split = train_test_split(x_values, y_values, test_size=0.18, shuffle=False)
    x_train, x_test, y_train, y_test = split
    models = [
        make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        RandomForestRegressor(n_estimators=160, random_state=42, min_samples_leaf=3),
        GradientBoostingRegressor(random_state=42),
    ]
    predictions = []
    fitted = []
    maes = []
    for model in models:
        model.fit(x_train, y_train)
        pred = model.predict(x_test)
        predictions.append(pred)
        maes.append(mean_absolute_error(y_test, pred))
        fitted.append(model)
    ensemble_pred = np.mean(np.vstack(predictions), axis=0)
    mae = mean_absolute_error(y_test, ensemble_pred)
    latest = x_values.tail(1)
    next_predictions = [float(model.predict(latest)[0]) for model in fitted]
    return {
        "models": fitted,
        "next_price": float(np.mean(next_predictions)),
        "spread": float(np.std(next_predictions)),
        "mae": float(mae),
        "model_mae": [float(value) for value in maes],
    }
