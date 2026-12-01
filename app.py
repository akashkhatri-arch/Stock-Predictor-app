"""Application entry point for StockSense."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.styles import APP_STYLESHEET
from utils.logging_config import configure_logging


def main() -> int:
    """Start the desktop application."""
    configure_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("StockSense")
    app.setOrganizationName("Portfolio Labs")
    app.setStyleSheet(APP_STYLESHEET)

    Path("models/cache").mkdir(parents=True, exist_ok=True)
    Path("data/cache").mkdir(parents=True, exist_ok=True)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
