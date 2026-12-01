"""Technical indicator calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of OHLCV data with core dashboard indicators."""
    df = data.copy()
    df["EMA20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["EMA50"] = df["Close"].ewm(span=50, adjust=False).mean()
    df["RSI"] = rsi(df["Close"])
    macd_line, signal, hist = macd(df["Close"])
    df["MACD"] = macd_line
    df["MACDSignal"] = signal
    df["MACDHist"] = hist
    upper, middle, lower = bollinger_bands(df["Close"])
    df["BBUpper"] = upper
    df["BBMiddle"] = middle
    df["BBLower"] = lower
    df["ATR"] = atr(df)
    df["TrendStrength"] = trend_strength(df)
    return df.dropna().copy()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = -delta.clip(upper=0).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def macd(close: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    line = ema12 - ema26
    signal = line.ewm(span=9, adjust=False).mean()
    return line, signal, line - signal


def bollinger_bands(close: pd.Series, period: int = 20, width: float = 2.0) -> tuple[pd.Series, pd.Series, pd.Series]:
    middle = close.rolling(period).mean()
    std = close.rolling(period).std()
    return middle + width * std, middle, middle - width * std


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift()).abs()
    low_close = (df["Low"] - df["Close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return true_range.rolling(period).mean()


def trend_strength(df: pd.DataFrame, period: int = 20) -> pd.Series:
    slope = df["Close"].pct_change(period)
    volatility = df["Close"].pct_change().rolling(period).std().replace(0, np.nan)
    return (slope / volatility).clip(-5, 5)
