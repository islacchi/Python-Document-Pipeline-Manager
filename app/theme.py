"""Dark theme for the desktop app (a single Qt stylesheet, like CSS)."""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

STYLESHEET = """
* {
    font-family: "Segoe UI";
    font-size: 10pt;
}

QMainWindow, QWidget {
    background: #0e1117;
    color: #e8ecf3;
}

/* ── Sidebar ─────────────────────────────────────────────── */
QWidget#sidebar {
    background: #12161f;
    border-right: 1px solid #1f2633;
}
QLabel#appTitle {
    font-size: 17pt;
    font-weight: 700;
    color: #f4f7fc;
}
QLabel#appSubtitle {
    font-size: 9pt;
    color: #7d879b;
}
QLabel#sidebarFooter {
    font-size: 8.5pt;
    color: #667086;
}

QPushButton#navButton {
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-radius: 8px;
    background: transparent;
    color: #aab4c6;
    font-size: 10pt;
}
QPushButton#navButton:hover {
    background: #1a202c;
    color: #e8ecf3;
}
QPushButton#navButton:checked {
    background: #23324d;
    color: #ffffff;
    font-weight: 600;
}

/* ── Headings ───────────────────────────────────────────── */
QLabel#pageTitle {
    font-size: 21pt;
    font-weight: 700;
    color: #f4f7fc;
}
QLabel#pageSubtitle {
    font-size: 10pt;
    color: #8b95a8;
}
QLabel#sectionTitle {
    font-size: 12pt;
    font-weight: 600;
    color: #dfe6f2;
}
QLabel#fieldLabel {
    font-size: 9.5pt;
    font-weight: 600;
    color: #c3ccdb;
}
QLabel#mutedLabel {
    color: #7d879b;
    font-size: 9pt;
}
QLabel#runStatus {
    color: #8b95a8;
    font-size: 9.5pt;
}
QLabel#runStatus[state="ok"]   { color: #34d399; }
QLabel#runStatus[state="err"]  { color: #f87171; }
QLabel#runStatus[state="warn"] { color: #fbbf24; }
QLabel#depWarning {
    color: #fbbf24;
    font-size: 9pt;
}

/* ── Cards ──────────────────────────────────────────────── */
QFrame#card {
    background: #161b25;
    border: 1px solid #232b3a;
    border-radius: 12px;
}
QFrame#toolCard {
    background: #161b25;
    border: 1px solid #232b3a;
    border-radius: 12px;
}
QFrame#toolCard:hover {
    border: 1px solid #35507f;
}
QLabel#cardTitle {
    font-size: 12pt;
    font-weight: 600;
    color: #eef2f9;
}

/* ── Buttons ────────────────────────────────────────────── */
QPushButton {
    background: #1d2432;
    color: #dfe6f2;
    border: 1px solid #2b3446;
    border-radius: 8px;
    padding: 7px 16px;
}
QPushButton:hover  { background: #253044; }
QPushButton:pressed { background: #1a2230; }
QPushButton:disabled { color: #5b6476; background: #161b25; border-color: #202736; }

QPushButton#primaryButton {
    background: #3d6fe0;
    border: 1px solid #4f80ee;
    color: #ffffff;
    font-weight: 600;
    padding: 8px 20px;
}
QPushButton#primaryButton:hover  { background: #4a7ceb; }
QPushButton#primaryButton:pressed { background: #3562c8; }
QPushButton#primaryButton:disabled {
    background: #232c40;
    border-color: #2a3448;
    color: #5b6476;
}

QPushButton#dangerButton {
    background: #3a1d24;
    border: 1px solid #5c2b36;
    color: #f0a3b0;
}
QPushButton#dangerButton:hover { background: #4a2430; }
QPushButton#dangerButton:disabled { background: #171a21; border-color: #242a36; color: #5b6476; }

QPushButton#linkButton {
    background: transparent;
    border: none;
    color: #6f9dff;
    padding: 4px 6px;
}
QPushButton#linkButton:hover { color: #9dbdff; text-decoration: underline; }

/* ── Inputs ────────────────────────────────────────────── */
QLineEdit, QSpinBox, QComboBox {
    background: #0f141d;
    border: 1px solid #2a3345;
    border-radius: 8px;
    padding: 7px 10px;
    color: #e8ecf3;
    selection-background-color: #3d6fe0;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #4f80ee; }
QLineEdit::placeholder { color: #5b6476; }

QCheckBox { color: #c3ccdb; spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px;
    border: 1px solid #3a4458;
    border-radius: 4px;
    background: #0f141d;
}
QCheckBox::indicator:checked {
    background: #3d6fe0;
    border-color: #4f80ee;
}

/* ── Tabs ──────────────────────────────────────────────── */
QTabWidget::pane { border: 1px solid #232b3a; border-radius: 10px; top: -1px; }
QTabBar::tab {
    background: transparent;
    color: #8b95a8;
    padding: 8px 16px;
    margin-right: 4px;
    border-bottom: 2px solid transparent;
}
QTabBar::tab:hover { color: #dfe6f2; }
QTabBar::tab:selected { color: #ffffff; border-bottom: 2px solid #4f80ee; }

/* ── Progress ──────────────────────────────────────────── */
QProgressBar {
    background: #0f141d;
    border: 1px solid #232b3a;
    border-radius: 6px;
    height: 10px;
    text-align: center;
}
QProgressBar::chunk {
    background: #4f80ee;
    border-radius: 5px;
}

/* ── Console ───────────────────────────────────────────── */
QPlainTextEdit#console {
    background: #0a0d13;
    border: 1px solid #1d2432;
    border-radius: 10px;
    color: #c9d4e3;
    selection-background-color: #2b4a86;
    padding: 8px;
}

/* ── Tables ────────────────────────────────────────────── */
QTableWidget {
    background: #121722;
    border: 1px solid #232b3a;
    border-radius: 10px;
    gridline-color: #1d2432;
    alternate-background-color: #151b27;
    selection-background-color: #23324d;
    selection-color: #ffffff;
}
QHeaderView::section {
    background: #161b25;
    color: #8b95a8;
    border: none;
    border-bottom: 1px solid #232b3a;
    padding: 8px;
    font-weight: 600;
}
QTableWidget::item { padding: 4px; }

/* ── Scrollbars ────────────────────────────────────────── */
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #2a3345; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #3a4458; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #2a3345; border-radius: 4px; min-width: 30px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QToolTip {
    background: #1d2432;
    color: #e8ecf3;
    border: 1px solid #2b3446;
    padding: 4px 8px;
}
"""


def apply_theme(app: QApplication) -> None:
    """Apply the dark theme to the whole application."""
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLESHEET)
