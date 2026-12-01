# QuantumStock AI

A professional dark-theme desktop stock prediction dashboard built with Python, PyQt6, Plotly, Pandas, NumPy, Scikit-Learn, TensorFlow/Keras, and yfinance.

The app downloads historical market data, renders interactive Plotly charts, computes trading indicators, recognizes chart patterns, searches for historical analogs, trains a hybrid Transformer + LSTM model with attention, runs ensemble and Monte Carlo forecasts, analyzes news sentiment, and produces AI-assisted buy/sell recommendations.

> This project is educational and portfolio-oriented. It is not financial advice.

## Features

- Search any stock ticker supported by Yahoo Finance.
- Automatic historical OHLCV download.
- Candlestick chart with EMA 20, EMA 50, Bollinger Bands, and prediction overlay.
- Volume, RSI, and MACD charts.
- Hybrid Transformer + LSTM prediction engine with attention layers.
- Uses the previous 60 candles as model input.
- Predicts next-day close and seven-day trend.
- Monte Carlo confidence intervals.
- Local model caching and automatic retraining when cached models become stale.
- GPU support through TensorFlow when available.
- Pattern recognition for Head and Shoulders, Double Top, Double Bottom, Ascending Triangle, Descending Triangle, Bull Flag, and Bear Flag.
- Historical similarity search with top 10 analogs and after-pattern outcomes.
- Probability of price increase, decrease, and sideways movement.
- Sentiment analysis from Yahoo Finance news headlines.
- AI panel with predicted price, confidence, sentiment, risk score, and recommendation.
- Backtesting module with win rate, estimated P/L, MAE, RMSE, and directional accuracy.
- Multithreaded loading so the UI remains responsive.
- Modern dark glassmorphism dashboard styling.

## Installation

```bash
cd stock_predictor
pip install -r requirements.txt
python app.py
```

TensorFlow can take several minutes to install. GPU acceleration is used automatically when your TensorFlow installation can see a compatible GPU.

## Project Structure

```text
stock_predictor/
├── app.py
├── ui/
│   ├── __init__.py
│   ├── main_window.py
│   ├── styles.py
│   └── workers.py
├── models/
│   ├── __init__.py
│   └── hybrid_model.py
├── indicators/
│   ├── __init__.py
│   └── technical.py
├── prediction/
│   ├── __init__.py
│   ├── backtester.py
│   ├── ensemble.py
│   ├── forecasting.py
│   ├── patterns.py
│   ├── recommendation.py
│   ├── sentiment.py
│   └── similarity.py
├── data/
│   ├── __init__.py
│   └── market_data.py
├── assets/
│   └── README.md
└── utils/
    ├── __init__.py
    ├── config.py
    └── logging_config.py
```

## Notes

- The first model training run for a ticker can take time. Subsequent runs use cached models in `models/cache`.
- If a ticker has too little historical data, the app falls back gracefully and reports the issue in the status bar.
- Free news feeds are limited; if news cannot be fetched, neutral sentiment is used.
