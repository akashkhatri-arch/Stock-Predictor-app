"""Configuration constants."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
MODEL_CACHE_DIR = ROOT_DIR / "models" / "cache"
DATA_CACHE_DIR = ROOT_DIR / "data" / "cache"

DEFAULT_TICKER = "AAPL"
DEFAULT_PERIOD = "5y"
DEFAULT_INTERVAL = "1d"
LOOKBACK_WINDOW = 60
FORECAST_DAYS = 7
MODEL_MAX_AGE_DAYS = 7
