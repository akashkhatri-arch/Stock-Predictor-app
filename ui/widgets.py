"""Reusable custom widgets for the trading dashboard."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget


class CircularGauge(QWidget):
    """Compact neon circular gauge used for decision scores."""

    def __init__(self, title: str, suffix: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.title = title
        self.suffix = suffix
        self.value = 0.0
        self.caption = "--"
        self.setMinimumSize(118, 118)

    def set_value(self, value: float, caption: str = "") -> None:
        self.value = max(0.0, min(100.0, float(value)))
        self.caption = caption
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(14, 18, -14, -18)
        size = min(rect.width(), rect.height())
        rect.setWidth(size)
        rect.setHeight(size)
        rect.moveCenter(self.rect().center())

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#06111f"))
        painter.drawEllipse(rect)

        base_pen = QPen(QColor("#1f3a52"), 8)
        base_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(base_pen)
        painter.drawArc(rect, 220 * 16, -260 * 16)

        color = QColor("#00e5ff") if self.value >= 50 else QColor("#ff4d6d")
        glow_pen = QPen(color, 8)
        glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(glow_pen)
        painter.drawArc(rect, 220 * 16, int(-260 * 16 * (self.value / 100)))

        painter.setPen(QColor("#dff7ff"))
        value_font = QFont("Segoe UI", 15, QFont.Weight.Bold)
        painter.setFont(value_font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{self.value:.0f}{self.suffix}")

        painter.setPen(QColor("#7dd3fc"))
        title_font = QFont("Segoe UI", 8, QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.drawText(0, 2, self.width(), 18, Qt.AlignmentFlag.AlignCenter, self.title)

        painter.setPen(QColor("#8aa4b8"))
        caption_font = QFont("Segoe UI", 7)
        painter.setFont(caption_font)
        painter.drawText(0, self.height() - 18, self.width(), 14, Qt.AlignmentFlag.AlignCenter, self.caption)
