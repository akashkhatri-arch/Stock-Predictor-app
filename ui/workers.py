"""Background workers for responsive data loading and forecasting."""

from __future__ import annotations

import traceback

from PyQt6.QtCore import QObject, QRunnable, pyqtSignal, pyqtSlot

from data.market_data import MarketDataService
from indicators.technical import add_indicators
from prediction.backtester import run_backtest
from prediction.decision_analysis import build_decision_intelligence
from prediction.forecasting import institutional_forecast
from prediction.patterns import detect_patterns
from prediction.recommendation import generate_recommendation
from prediction.sentiment import analyze_news_sentiment
from prediction.similarity import find_similar_patterns


class WorkerSignals(QObject):
    started = pyqtSignal(str)
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)


class AnalysisWorker(QRunnable):
    """Runs the full market analysis pipeline away from the UI thread."""

    def __init__(self, ticker: str, period: str, force_retrain: bool = False) -> None:
        super().__init__()
        self.ticker = ticker
        self.period = period
        self.force_retrain = force_retrain
        self.signals = WorkerSignals()

    @pyqtSlot()
    def run(self) -> None:
        try:
            self.signals.started.emit(f"Loading {self.ticker.upper()} market data...")
            service = MarketDataService()
            raw = service.download(self.ticker, period=self.period, interval="1d")

            self.signals.progress.emit("Computing institutional indicators...")
            data = add_indicators(raw)

            self.signals.progress.emit("Training ensemble and hybrid AI forecaster...")
            forecast = institutional_forecast(self.ticker, data, force_retrain=self.force_retrain)

            self.signals.progress.emit("Scanning chart patterns and historical analogs...")
            patterns = detect_patterns(data)
            similarity, probabilities = find_similar_patterns(data)

            self.signals.progress.emit("Reading financial news sentiment...")
            sentiment = analyze_news_sentiment(self.ticker)
            recommendation = generate_recommendation(data, forecast, probabilities, sentiment)
            decision_intelligence = build_decision_intelligence(data, forecast, probabilities, recommendation)

            self.signals.progress.emit("Running backtest...")
            backtest = run_backtest(data)

            self.signals.finished.emit({
                "ticker": self.ticker.upper(),
                "data": data,
                "forecast": forecast,
                "patterns": patterns,
                "similarity": similarity,
                "probabilities": probabilities,
                "sentiment": sentiment,
                "recommendation": recommendation,
                "decision_intelligence": decision_intelligence,
                "backtest": backtest,
            })
        except Exception as exc:
            self.signals.error.emit(f"{exc}\n\n{traceback.format_exc()}")
