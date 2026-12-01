"""Centralized visual styling for the PyQt6 dashboard."""

APP_STYLESHEET = """
QMainWindow {
    background: #000000;
    color: #edf6ff;
}
QWidget {
    background: #000000;
    color: #edf6ff;
    font-family: Segoe UI, Inter, Arial;
    font-size: 13px;
}
QFrame#AppShell {
    background: qradialgradient(cx:0.15, cy:0.05, radius:1.1,
        stop:0 #0b2a45, stop:0.28 #061727, stop:0.72 #020711, stop:1 #000000);
    border: 2px solid rgba(226, 246, 255, 205);
    border-radius: 20px;
}
QFrame#GlassPanel {
    background: rgba(2, 12, 24, 215);
    border: 1px solid rgba(56, 189, 248, 78);
    border-radius: 14px;
}
QFrame#MetricCard {
    background: rgba(10, 26, 42, 235);
    border: 1px solid rgba(56, 189, 248, 55);
    border-radius: 12px;
}
QLabel#Title {
    font-size: 24px;
    font-weight: 800;
    color: #f8fafc;
}
QLabel#Subtitle {
    color: #94a3b8;
}
QLabel#MetricValue {
    font-size: 17px;
    font-weight: 800;
    color: #f8fbff;
}
QLabel#MetricLabel {
    color: #7dd3fc;
    font-size: 10px;
    text-transform: uppercase;
}
QLineEdit {
    background: #070707;
    border: 1px solid rgba(125, 211, 252, 90);
    border-radius: 10px;
    padding: 10px 12px;
    selection-background-color: #22d3ee;
}
QComboBox {
    background: #070707;
    border: 1px solid rgba(125, 211, 252, 90);
    border-radius: 10px;
    padding: 8px 10px;
}
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #06b6d4, stop:0.55 #3b82f6, stop:1 #8b5cf6);
    border: 0;
    border-radius: 10px;
    color: white;
    font-weight: 700;
    padding: 10px 16px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #22d3ee, stop:0.55 #60a5fa, stop:1 #a78bfa);
}
QPushButton:disabled {
    background: #334155;
    color: #94a3b8;
}
QTabWidget::pane {
    border: 1px solid rgba(56, 189, 248, 55);
    border-radius: 12px;
    background: #000000;
}
QTabBar::tab {
    background: #020711;
    color: #94a3b8;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 16px;
}
QTabBar::tab:selected {
    color: white;
    background: #123b9c;
}
QTableWidget {
    background: rgba(0, 5, 12, 225);
    border: 1px solid rgba(56, 189, 248, 45);
    border-radius: 10px;
    gridline-color: rgba(148, 163, 184, 35);
}
QHeaderView::section {
    background: #071527;
    color: #cbd5e1;
    border: 0;
    padding: 8px;
}
QProgressBar {
    border: 1px solid rgba(148, 163, 184, 70);
    border-radius: 8px;
    background: #050505;
    text-align: center;
}
QProgressBar::chunk {
    border-radius: 8px;
    background: #22d3ee;
}
QStatusBar {
    background: #000000;
    color: #cbd5e1;
}
QScrollArea {
    background: transparent;
    border: 0;
}
QScrollBar:vertical {
    background: #020711;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #164e63;
    border-radius: 5px;
}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0;
}
QSplitter::handle {
    background: rgba(56, 189, 248, 80);
    border-radius: 3px;
}
QSplitter::handle:vertical {
    height: 7px;
    margin-left: 22px;
    margin-right: 22px;
}
QSplitter::handle:horizontal {
    width: 2px;
    margin-top: 15px;
    margin-bottom: 15px;
}
QSplitter::handle:hover {
    background: rgba(34, 211, 238, 150);
}
"""
