"""Main PyQt6 dashboard window."""

from __future__ import annotations

import re

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots
from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QThreadPool, Qt, QUrl
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QSizePolicy,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView

from ui.widgets import CircularGauge
from ui.workers import AnalysisWorker
from utils.config import DEFAULT_PERIOD, DEFAULT_TICKER, FORECAST_DAYS
from utils.config import DATA_CACHE_DIR


PLOT_TEMPLATE = "plotly_dark"
BACKGROUND = "#000000"
GRID = "rgba(148, 163, 184, 0.24)"


class MainWindow(QMainWindow):
    """Professional trading dashboard."""

    def __init__(self) -> None:
        super().__init__()
        self.thread_pool = QThreadPool.globalInstance()
        self.setWindowTitle("StockSense - AI Market Forecast Terminal")
        self.resize(1480, 940)
        self.setMinimumSize(1180, 760)
        self._build_ui()
        self._fade_in()
        self.run_analysis()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(0)

        shell = QFrame(objectName="AppShell")
        shell_layout = QVBoxLayout(shell)
        shell_layout.setContentsMargins(16, 14, 16, 14)
        shell_layout.setSpacing(12)
        shell_layout.addWidget(self._top_bar())
        shell_layout.addLayout(self._content_grid(), 1)
        layout.addWidget(shell)
        self.statusBar().showMessage("Ready")
        self.setCentralWidget(root)

    def _top_bar(self) -> QWidget:
        panel = QFrame(objectName="GlassPanel")
        row = QHBoxLayout(panel)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(12)

        title_box = QVBoxLayout()
        title = QLabel("StockSense", objectName="Title")
        subtitle = QLabel("AI market forecast and decision intelligence terminal", objectName="Subtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        row.addLayout(title_box, 1)

        self.ticker_input = QLineEdit(DEFAULT_TICKER)
        self.ticker_input.setPlaceholderText("Ticker, e.g. AAPL, MSFT, NVDA")
        self.ticker_input.returnPressed.connect(self.run_analysis)
        self.ticker_input.setMaximumWidth(260)
        row.addWidget(self.ticker_input)

        self.period_select = QComboBox()
        self.period_select.addItems(["1y", "2y", "5y", "10y", "max"])
        self.period_select.setCurrentText(DEFAULT_PERIOD)
        row.addWidget(self.period_select)

        self.retrain_box = QCheckBox("Retrain")
        row.addWidget(self.retrain_box)

        self.search_button = QPushButton("Analyze")
        self.search_button.clicked.connect(self.run_analysis)
        row.addWidget(self.search_button)

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(160)
        self.progress.setRange(0, 0)
        self.progress.hide()
        row.addWidget(self.progress)
        return panel

    def _content_grid(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setSpacing(10)

        self.ai_panel = self._decision_panel()
        self.tabs = QTabWidget()
        self.chart_view = QWebEngineView()
        self.indicator_view = QWebEngineView()
        self.backtest_view = QWebEngineView()
        for view in (self.chart_view, self.indicator_view, self.backtest_view):
            view.setStyleSheet("background: #000000; border: 0;")
        self._set_loading_page(self.chart_view, "Price chart loading...")
        self._set_loading_page(self.indicator_view, "Indicator chart loading...")
        self._set_loading_page(self.backtest_view, "Backtest chart loading...")
        self.tabs.addTab(self.chart_view, "Price")
        self.tabs.addTab(self.indicator_view, "Indicators")
        self.tabs.addTab(self.backtest_view, "Backtest")

        chart_panel = QFrame(objectName="GlassPanel")
        chart_panel.setMinimumHeight(400)
        chart_panel.setSizePolicy(
                   QSizePolicy.Policy.Expanding,
                   QSizePolicy.Policy.Expanding
        )
        chart_layout = QVBoxLayout(chart_panel)
        chart_layout.setContentsMargins(8, 8, 8, 8)
        chart_layout.addWidget(self.tabs)

        intelligence_panel = self._intelligence_panel()
        intelligence_panel.setMinimumHeight(220)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(2)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(chart_panel)
        splitter.addWidget(intelligence_panel)
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([1000, 450])

        grid.addWidget(self.ai_panel, 0, 0)
        grid.addWidget(splitter, 1, 0)
        grid.setRowStretch(1, 1)
        return grid

    def _decision_panel(self) -> QWidget:
        panel = QFrame(objectName="GlassPanel")
        row = QHBoxLayout(panel)
        row.setContentsMargins(12, 10, 12, 10)
        row.setSpacing(10)

        self.decision_gauge = CircularGauge("Decision Score")
        self.confidence_gauge = CircularGauge("Confidence", "%")
        row.addWidget(self.decision_gauge)
        row.addWidget(self.confidence_gauge)

        self.metric_labels: dict[str, QLabel] = {}
        for key, label in [
            ("predicted", "Predicted Price"),
            ("last_price", "Current Price"),
            ("sentiment", "Market Sentiment"),
            ("risk", "Risk Score"),
            ("recommendation", "Recommendation"),
            ("why_action", "Why Buy/Sell"),
            ("trend", "7-Day Trend"),
        ]:
            card = QFrame(objectName="MetricCard")
            box = QVBoxLayout(card)
            box.setContentsMargins(14, 12, 14, 12)
            text = QLabel(label, objectName="MetricLabel")
            value = QLabel("--", objectName="MetricValue")
            if key == "why_action":
                value.setStyleSheet("font-size: 13px; font-weight: 700; color: #e2e8f0;")
            value.setWordWrap(True)
            box.addWidget(text)
            box.addWidget(value)
            row.addWidget(card)
            self.metric_labels[key] = value
        return panel

    def _intelligence_panel(self) -> QWidget:
        panel = QFrame(objectName="GlassPanel")
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(8)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        layout = QGridLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        patterns_title = QLabel("Pattern Recognition", objectName="Title")
        patterns_title.setStyleSheet("font-size: 18px;")
        layout.addWidget(patterns_title, 0, 0)
        self.pattern_table = QTableWidget(0, 2)
        self.pattern_table.setHorizontalHeaderLabels(["Pattern", "Detected"])
        self.pattern_table.horizontalHeader().setStretchLastSection(True)
        self.pattern_table.setMinimumHeight(210)
        layout.addWidget(self.pattern_table, 1, 0)

        prob_title = QLabel("Historical Similarity", objectName="Title")
        prob_title.setStyleSheet("font-size: 18px;")
        layout.addWidget(prob_title, 0, 1)
        self.probability_label = QLabel("Increase -- | Decrease -- | Sideways --")
        self.probability_label.setWordWrap(True)
        layout.addWidget(self.probability_label, 1, 1, alignment=Qt.AlignmentFlag.AlignTop)
        self.similarity_table = QTableWidget(0, 4)
        self.similarity_table.setHorizontalHeaderLabels(["End", "Similarity", "7D Return", "Outcome"])
        self.similarity_table.horizontalHeader().setStretchLastSection(True)
        self.similarity_table.setMinimumHeight(210)
        layout.addWidget(self.similarity_table, 2, 1)

        self.news_label = QLabel("News sentiment headlines will appear after analysis.")
        self.news_label.setWordWrap(True)
        self.news_label.setObjectName("Subtitle")
        layout.addWidget(self.news_label, 2, 0)

        decision_title = QLabel("Decision Intelligence", objectName="Title")
        decision_title.setStyleSheet("font-size: 18px;")
        layout.addWidget(decision_title, 3, 0)

        self.past_decision_label = QLabel("Past decision analysis will appear after analysis.")
        self.past_decision_label.setWordWrap(True)
        self.past_decision_label.setObjectName("Subtitle")
        layout.addWidget(self.past_decision_label, 3, 1)

        self.decision_table = QTableWidget(0, 4)
        self.decision_table.setHorizontalHeaderLabels(["Date", "Decision", "RSI", "Result"])
        self.decision_table.horizontalHeader().setStretchLastSection(True)
        self.decision_table.setMinimumHeight(190)
        layout.addWidget(self.decision_table, 4, 0)

        self.strength_label = QLabel("Strength: --")
        self.strength_label.setWordWrap(True)
        layout.addWidget(self.strength_label, 4, 1)

        self.weakness_label = QLabel("Weakness: --")
        self.weakness_label.setWordWrap(True)
        layout.addWidget(self.weakness_label, 5, 0)

        self.reminder_label = QLabel("Reminder: RSI | Price | Trend")
        self.reminder_label.setWordWrap(True)
        self.reminder_label.setObjectName("Subtitle")
        layout.addWidget(self.reminder_label, 5, 1)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        return panel

    def run_analysis(self) -> None:
        ticker = self.ticker_input.text().strip().upper()
        if not ticker:
            QMessageBox.warning(self, "Ticker required", "Enter a stock ticker first.")
            return
        self.search_button.setDisabled(True)
        self.progress.show()
        self.statusBar().showMessage(f"Starting {ticker} analysis...")
        worker = AnalysisWorker(ticker, self.period_select.currentText(), self.retrain_box.isChecked())
        worker.signals.started.connect(self.statusBar().showMessage)
        worker.signals.progress.connect(self.statusBar().showMessage)
        worker.signals.finished.connect(self._analysis_finished)
        worker.signals.error.connect(self._analysis_error)
        self.thread_pool.start(worker)

    def _analysis_finished(self, payload: dict) -> None:
        self.search_button.setDisabled(False)
        self.progress.hide()
        ticker = payload["ticker"]
        self.statusBar().showMessage(f"{ticker} analysis complete.")
        self._update_metrics(payload)
        self._update_tables(payload)
        self._render_price_chart(payload)
        self._render_indicator_chart(payload)
        self._render_backtest_chart(payload)

    def _analysis_error(self, message: str) -> None:
        self.search_button.setDisabled(False)
        self.progress.hide()
        self.statusBar().showMessage("Analysis failed.")
        QMessageBox.critical(self, "Analysis failed", message[:4000])

    def _update_metrics(self, payload: dict) -> None:
        forecast = payload["forecast"]
        recommendation = payload["recommendation"]
        decision_score = max(0, min(100, (float(recommendation["score"]) + 2.5) / 5 * 100))
        self.decision_gauge.set_value(decision_score, str(recommendation["recommendation"]))
        self.confidence_gauge.set_value(float(forecast["confidence"]) * 100, str(forecast["trend"]))
        self.metric_labels["predicted"].setText(f"${forecast['next_price']:,.2f}")
        self.metric_labels["last_price"].setText(f"${forecast['last_close']:,.2f}")
        self.metric_labels["sentiment"].setText(str(recommendation["market_sentiment"]))
        self.metric_labels["risk"].setText(f"{recommendation['risk_score']:.0f}/100")
        self.metric_labels["recommendation"].setText(str(recommendation["recommendation"]))
        self.metric_labels["why_action"].setText(str(recommendation["why_action"]))
        self.metric_labels["trend"].setText(str(forecast["trend"]))

    def _update_tables(self, payload: dict) -> None:
        patterns = payload["patterns"]
        self.pattern_table.setRowCount(len(patterns))
        for row, (name, detected) in enumerate(patterns.items()):
            self.pattern_table.setItem(row, 0, QTableWidgetItem(name))
            self.pattern_table.setItem(row, 1, QTableWidgetItem("Yes" if detected else "No"))

        probabilities = payload["probabilities"]
        self.probability_label.setText(
            f"Increase {probabilities['increase'] * 100:.1f}% | "
            f"Decrease {probabilities['decrease'] * 100:.1f}% | "
            f"Sideways {probabilities['sideways'] * 100:.1f}%"
        )

        similarity = payload["similarity"]
        self.similarity_table.setRowCount(len(similarity))
        for row, item in similarity.iterrows():
            values = [
                item["End"],
                f"{item['Similarity']:.3f}",
                f"{item['Next7DReturn'] * 100:.2f}%",
                item["Outcome"],
            ]
            for col, value in enumerate(values):
                self.similarity_table.setItem(row, col, QTableWidgetItem(str(value)))

        headlines = payload["sentiment"].get("headlines", [])
        self.news_label.setText("\n".join(headlines[:4]) if headlines else "No recent headlines available; neutral sentiment used.")
        self._update_decision_intelligence(payload["decision_intelligence"])

    def _update_decision_intelligence(self, intelligence: dict) -> None:
        past = intelligence["past_decisions"]
        self.past_decision_label.setText(str(past["summary"]))

        rows = past["rows"]
        self.decision_table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            values = [
                row["date"],
                row["decision"],
                f"{row['rsi']:.1f}",
                f"{row['result']} ({row['return'] * 100:.1f}%)",
            ]
            for column_index, value in enumerate(values):
                self.decision_table.setItem(row_index, column_index, QTableWidgetItem(str(value)))

        self.strength_label.setText("Strength:\n" + "\n".join(f"- {item}" for item in intelligence["strengths"]))
        self.weakness_label.setText("Weakness:\n" + "\n".join(f"- {item}" for item in intelligence["weaknesses"]))
        self.reminder_label.setText("Reminder:\n" + "\n".join(f"- {item}" for item in intelligence["reminders"]))

    def _render_price_chart(self, payload: dict) -> None:
        df = payload["data"].tail(260)
        forecast = payload["forecast"]
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.72, 0.28], vertical_spacing=0.03)
        fig.add_trace(go.Candlestick(
            x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
            name="OHLC", increasing_line_color="#22c55e", decreasing_line_color="#ef4444",
        ), row=1, col=1)
        for column, color, width in [
            ("EMA20", "#38bdf8", 1.5),
            ("EMA50", "#f59e0b", 1.5),
            ("BBUpper", "rgba(167,139,250,0.7)", 1),
            ("BBLower", "rgba(167,139,250,0.7)", 1),
        ]:
            fig.add_trace(go.Scatter(x=df.index, y=df[column], name=column, mode="lines", line=dict(color=color, width=width)), row=1, col=1)
        future_dates = pd.bdate_range(df.index[-1] + pd.tseries.offsets.BDay(1), periods=FORECAST_DAYS)
        path = forecast["forecast_path"]
        mc = forecast["monte_carlo"]
        fig.add_trace(go.Scatter(x=future_dates, y=path, name="AI Forecast", mode="lines+markers", line=dict(color="#22d3ee", width=3)), row=1, col=1)
        fig.add_trace(go.Scatter(x=future_dates, y=mc["upper"], name="Upper CI", mode="lines", line=dict(color="rgba(34,211,238,0.25)")), row=1, col=1)
        fig.add_trace(go.Scatter(x=future_dates, y=mc["lower"], name="Lower CI", mode="lines", fill="tonexty", fillcolor="rgba(34,211,238,0.12)", line=dict(color="rgba(34,211,238,0.25)")), row=1, col=1)
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume", marker_color="#475569"), row=2, col=1)
        self._finish_plot(fig, "")
        self._load_plot(self.chart_view, fig, f"{payload['ticker']}_price.html")

    def _render_indicator_chart(self, payload: dict) -> None:
        df = payload["data"].tail(260)
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, subplot_titles=("RSI", "MACD"), vertical_spacing=0.08)
        fig.add_trace(go.Scatter(x=df.index, y=df["RSI"], name="RSI", line=dict(color="#a78bfa", width=2)), row=1, col=1)
        fig.add_hline(y=70, line_dash="dot", line_color="#ef4444", row=1, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color="#22c55e", row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["MACD"], name="MACD", line=dict(color="#38bdf8", width=2)), row=2, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["MACDSignal"], name="Signal", line=dict(color="#f59e0b", width=2)), row=2, col=1)
        fig.add_trace(go.Bar(x=df.index, y=df["MACDHist"], name="Histogram", marker_color="#64748b"), row=2, col=1)
        self._finish_plot(fig, "Momentum Intelligence")
        self._load_plot(self.indicator_view, fig, f"{payload['ticker']}_indicators.html")

    def _render_backtest_chart(self, payload: dict) -> None:
        backtest = payload["backtest"]
        equity = backtest["equity_curve"]
        fig = go.Figure()
        fig.add_trace(go.Scatter(y=equity, mode="lines", name="Equity Curve", line=dict(color="#22c55e", width=3)))
        fig.add_annotation(
            x=0.02, y=0.96, xref="paper", yref="paper", showarrow=False, align="left",
            text=(
                f"Win Rate: {backtest['win_rate'] * 100:.1f}%<br>"
                f"P/L: ${backtest['profit_loss']:,.2f} ({backtest['profit_loss_pct'] * 100:.1f}%)<br>"
                f"MAE: {backtest['mae']:.2f}<br>"
                f"RMSE: {backtest['rmse']:.2f}<br>"
                f"Directional Accuracy: {backtest['directional_accuracy'] * 100:.1f}%<br>"
                f"Trades: {backtest['trades']}"
            ),
            bgcolor="rgba(15,23,42,0.75)", bordercolor="rgba(125,211,252,0.35)", borderwidth=1,
        )
        self._finish_plot(fig, "Prediction Backtest")
        self._load_plot(self.backtest_view, fig, f"{payload['ticker']}_backtest.html")

    @staticmethod
    def _finish_plot(fig: go.Figure, title: str) -> None:
        fig.update_layout(
            template=PLOT_TEMPLATE,
            title=None,
            paper_bgcolor=BACKGROUND,
            plot_bgcolor=BACKGROUND,
            font=dict(color="#e2e8f0", family="Segoe UI"),
            margin=dict(l=35, r=20, t=55, b=35),
            legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
            hovermode="x unified",
        )
        fig.update_xaxes(showgrid=True, gridcolor=GRID, rangeslider_visible=False)
        fig.update_yaxes(showgrid=True, gridcolor=GRID)

    def _fade_in(self) -> None:
        self.setWindowOpacity(0.0)
        animation = QPropertyAnimation(self, b"windowOpacity", self)
        animation.setDuration(450)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.start()
        self._animation = animation

    @staticmethod
    def _set_loading_page(view: QWebEngineView, message: str) -> None:
        view.setHtml(f"""
        <!doctype html>
        <html>
        <head>
            <style>
                html, body {{
                    height: 100%;
                    margin: 0;
                    background: #000000;
                    color: #cbd5e1;
                    font-family: Segoe UI, Arial, sans-serif;
                }}
                body {{
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }}
                .panel {{
                    padding: 24px 30px;
                    border: 1px solid rgba(125, 211, 252, 0.35);
                    border-radius: 14px;
                    background: #1a1a1a;
                    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.35);
                }}
            </style>
        </head>
        <body><div class="panel">{message}</div></body>
        </html>
        """)

    @staticmethod
    def _load_plot(view: QWebEngineView, fig: go.Figure, filename: str) -> None:
        chart_dir = DATA_CACHE_DIR / "charts"
        chart_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", filename)
        chart_path = chart_dir / safe_name
        pio.write_html(
            fig,
            file=str(chart_path),
            include_plotlyjs="directory",
            full_html=True,
            auto_open=False,
            config={"responsive": True, "displaylogo": False, "scrollZoom": True},
        )
        html = chart_path.read_text(encoding="utf-8")
        html = html.replace(
            "<head>",
            """<head>
            <style>
                html, body {
                    margin: 0 !important;
                    padding: 0 !important;
                    background: #000000 !important;
                    overflow: hidden;
                }
                .plotly-graph-div, .js-plotly-plot {
                    background: #000000 !important;
                }
            </style>
            """,
            1,
        )
        chart_path.write_text(html, encoding="utf-8")
        view.load(QUrl.fromLocalFile(str(chart_path.resolve())))
