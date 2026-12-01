"""Download and cache market data from Yahoo Finance."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import yfinance as yf

from utils.config import DATA_CACHE_DIR

LOGGER = logging.getLogger(__name__)


class MarketDataError(RuntimeError):
    """Raised when market data cannot be loaded."""


class MarketDataService:
    """Fetches OHLCV data and keeps a lightweight local CSV cache."""

    def __init__(self, cache_dir: Path = DATA_CACHE_DIR) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def download(self, ticker: str, period: str = "5y", interval: str = "1d") -> pd.DataFrame:
        ticker = ticker.strip().upper()
        if not ticker:
            raise MarketDataError("Ticker cannot be empty.")

        cache_path = self.cache_dir / f"{ticker}_{period}_{interval}.csv"
        try:
            data = yf.download(
                ticker,
                period=period,
                interval=interval,
                auto_adjust=False,
                progress=False,
                threads=True,
            )
            if data.empty:
                raise MarketDataError(f"No data returned for {ticker}.")
            data = self._normalize(data)
            data.to_csv(cache_path)
            return data
        except Exception as exc:
            LOGGER.warning("Live download failed for %s: %s", ticker, exc)
            if cache_path.exists():
                cached = pd.read_csv(cache_path, index_col=0, parse_dates=True)
                return self._normalize(cached)
            if isinstance(exc, MarketDataError):
                raise
            raise MarketDataError(f"Unable to download data for {ticker}: {exc}") from exc

    @staticmethod
    def _normalize(data: pd.DataFrame) -> pd.DataFrame:
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
        data = data.rename(columns=str.title)
        required = ["Open", "High", "Low", "Close", "Volume"]
        missing = [col for col in required if col not in data.columns]
        if missing:
            raise MarketDataError(f"Missing required columns: {', '.join(missing)}")
        if "Adj Close" not in data.columns:
            data["Adj Close"] = data["Close"]
        data = data[["Open", "High", "Low", "Close", "Adj Close", "Volume"]].copy()
        data.index = pd.to_datetime(data.index)
        data = data.sort_index().dropna()
        if len(data) < 120:
            raise MarketDataError("At least 120 candles are required for AI forecasting.")
        return data
