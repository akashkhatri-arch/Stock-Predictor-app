"""Hybrid Transformer + LSTM model with attention."""

from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from utils.config import LOOKBACK_WINDOW
from utils.config import MODEL_MAX_AGE_DAYS


FEATURE_COLUMNS = [
    "Close",
    "Volume",
    "EMA20",
    "EMA50",
    "RSI",
    "MACD",
    "MACDSignal",
    "BBUpper",
    "BBLower",
    "ATR",
]


def tensorflow_available() -> bool:
    try:
        import tensorflow  # noqa: F401
        return True
    except Exception:
        return False


def configure_gpu_if_available() -> list[str]:
    """Enable TensorFlow GPU memory growth when supported."""
    import tensorflow as tf

    gpus = tf.config.list_physical_devices("GPU")
    for gpu in gpus:
        try:
            tf.config.experimental.set_memory_growth(gpu, True)
        except Exception:
            pass
    return [gpu.name for gpu in gpus]


def build_hybrid_transformer_lstm(input_shape: tuple[int, int]):
    """Build a compact attention-enhanced sequence model."""
    from tensorflow.keras import Model
    from tensorflow.keras.layers import (
        Add,
        Bidirectional,
        Dense,
        Dropout,
        Input,
        LayerNormalization,
        LSTM,
        MultiHeadAttention,
    )
    from tensorflow.keras.optimizers import Adam

    inputs = Input(shape=input_shape)
    attention = MultiHeadAttention(num_heads=4, key_dim=32, dropout=0.1)(inputs, inputs)
    x = Add()([inputs, attention])
    x = LayerNormalization()(x)
    x = Bidirectional(LSTM(64, return_sequences=True))(x)
    attention_2 = MultiHeadAttention(num_heads=4, key_dim=32, dropout=0.1)(x, x)
    x = Add()([x, attention_2])
    x = LayerNormalization()(x)
    x = LSTM(48)(x)
    x = Dropout(0.2)(x)
    x = Dense(64, activation="relu")(x)
    x = Dropout(0.15)(x)
    outputs = Dense(1)(x)
    model = Model(inputs, outputs)
    model.compile(optimizer=Adam(learning_rate=0.001), loss="huber", metrics=["mae"])
    return model


class HybridPriceModel:
    """Prepares data, trains, caches, and forecasts close prices."""

    def __init__(self, ticker: str, model_dir: Path) -> None:
        self.ticker = ticker.upper()
        self.model_dir = model_dir
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.model_path = self.model_dir / f"{self.ticker}_hybrid.keras"
        self.scaler_path = self.model_dir / f"{self.ticker}_scaler.joblib"
        self.feature_scaler = MinMaxScaler()
        self.target_scaler = MinMaxScaler()
        self.model = None

    def prepare_sequences(self, df: pd.DataFrame, lookback: int = LOOKBACK_WINDOW) -> tuple[np.ndarray, np.ndarray]:
        import joblib

        features = df[FEATURE_COLUMNS].replace([np.inf, -np.inf], np.nan).dropna()
        target = features[["Close"]]
        scaled_features = self.feature_scaler.fit_transform(features)
        scaled_target = self.target_scaler.fit_transform(target)
        joblib.dump((self.feature_scaler, self.target_scaler), self.scaler_path)

        x_values, y_values = [], []
        for index in range(lookback, len(features)):
            x_values.append(scaled_features[index - lookback:index])
            y_values.append(scaled_target[index, 0])
        return np.asarray(x_values, dtype=np.float32), np.asarray(y_values, dtype=np.float32)

    def load_or_train(self, df: pd.DataFrame, force: bool = False, epochs: int = 18) -> None:
        if not tensorflow_available():
            raise RuntimeError("TensorFlow is not available.")
        import joblib
        from tensorflow.keras.models import load_model

        configure_gpu_if_available()
        x_values, y_values = self.prepare_sequences(df)
        if len(x_values) < 80:
            raise RuntimeError("Not enough training sequences for the neural model.")

        cache_is_fresh = self._cache_is_fresh()
        if self.model_path.exists() and self.scaler_path.exists() and cache_is_fresh and not force:
            self.model = load_model(self.model_path)
            self.feature_scaler, self.target_scaler = joblib.load(self.scaler_path)
            return

        self.model = build_hybrid_transformer_lstm((x_values.shape[1], x_values.shape[2]))
        validation_split = 0.15 if len(x_values) > 180 else 0.05
        self.model.fit(
            x_values,
            y_values,
            epochs=epochs,
            batch_size=32,
            validation_split=validation_split,
            verbose=0,
        )
        self.model.save(self.model_path)

    def _cache_is_fresh(self) -> bool:
        if not self.model_path.exists():
            return False
        modified = datetime.fromtimestamp(self.model_path.stat().st_mtime, tz=timezone.utc)
        age_days = (datetime.now(timezone.utc) - modified).days
        return age_days <= MODEL_MAX_AGE_DAYS

    def predict_next(self, df: pd.DataFrame) -> float:
        if self.model is None:
            raise RuntimeError("Model has not been trained or loaded.")
        features = df[FEATURE_COLUMNS].tail(LOOKBACK_WINDOW)
        scaled = self.feature_scaler.transform(features)
        prediction = self.model.predict(np.asarray([scaled], dtype=np.float32), verbose=0)
        return float(self.target_scaler.inverse_transform(prediction)[0, 0])

    def recursive_forecast(self, df: pd.DataFrame, days: int = 7) -> list[float]:
        forecasts = []
        working = df.copy()
        for _ in range(days):
            value = self.predict_next(working)
            forecasts.append(value)
            last = working.iloc[-1].copy()
            last["Close"] = value
            last["Open"] = working["Close"].iloc[-1]
            last["High"] = max(last["Open"], value) * 1.003
            last["Low"] = min(last["Open"], value) * 0.997
            next_index = working.index[-1] + pd.tseries.offsets.BDay(1)
            working.loc[next_index] = last
        return forecasts
