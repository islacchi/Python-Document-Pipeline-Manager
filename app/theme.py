"""Dark theme for the desktop app (a single Qt stylesheet, like CSS)."""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

STYLESHEET = """
* {
    font-family: "Segoe UI";
    font-size: 10pt;
}

/* Only top-level surfaces paint a background. Child widgets stay
   transparent so labels never draw dark boxes over cards or gradients. */
QWidget {
    color: #ecebe5;
    background: transparent;
}
QMainWindow, QDialog {
    background: #17181c;
}
QLabel {
    background: transparent;
}

/* ── Sidebar ─────────────────────────────────────────────── */
QWidget#sidebar {
    background: #131418;
    border-right: 1px solid #23242a;
}
QLabel#appTitle {
    font-size: 12pt;
    font-weight: 600;
    color: #f2f1ec;
}
QLabel#appSubtitle {
    font-size: 8pt;
    color: #6f6e67;
}
QLabel#navSection {
    font-size: 7.5pt;
    font-weight: 700;
    color: #5c5b55;
    padding: 2px 10px;
}
QLabel#sidebarFooter {
    font-size: 8.5pt;
    color: #55544f;
}

QPushButton#navButton {
    text-align: left;
    padding: 8px 12px;
    border: none;
    border-left: 2px solid transparent;
    border-radius: 6px;
    background: transparent;
    color: #a3a29a;
    font-size: 9.5pt;
}
QPushButton#navButton:hover {
    background: #1a1b20;
    color: #ecebe5;
}
QPushButton#navButton:checked {
    background: #211d14;
    border-left: 2px solid #d9a441;
    color: #f0e6d2;
    font-weight: 600;
}

/* ── Task bar ──────────────────────────────────────────── */
QFrame#taskBar {
    background: #131418;
    border-top: 1px solid #23242a;
}
QLabel#taskText {
    color: #8f8e86;
    font-size: 8.5pt;
}

/* ── Headings ───────────────────────────────────────────── */
QLabel#pageTitle {
    font-size: 19pt;
    font-weight: 600;
    color: #f2f1ec;
}
QLabel#pageSubtitle {
    font-size: 9.5pt;
    color: #9b9a92;
}
QLabel#sectionTitle {
    font-size: 10.5pt;
    font-weight: 600;
    color: #dedcd3;
}
QLabel#fieldLabel {
    font-size: 9pt;
    font-weight: 600;
    color: #c8c6bd;
}
QLabel#mutedLabel {
    color: #8f8e86;
    font-size: 8.5pt;
}

/* ── Status chips ──────────────────────────────────────── */
QLabel#statusChip {
    background: #1c1d22;
    color: #8f8e86;
    border: 1px solid #2b2c33;
    border-radius: 9px;
    padding: 2px 9px;
    font-size: 8pt;
    font-weight: 600;
}
QLabel#statusChip[state="running"] {
    background: #241f12; color: #e0b45c; border-color: #3f3419;
}
QLabel#statusChip[state="ok"] {
    background: #16211a; color: #8fc79a; border-color: #27392c;
}
QLabel#statusChip[state="err"] {
    background: #251618; color: #e08a8a; border-color: #3d2226;
}
QLabel#statusChip[state="warn"] {
    background: #241f12; color: #e0b45c; border-color: #3f3419;
}
QLabel#statusChip[state="info"] {
    background: #171d26; color: #93b4d8; border-color: #253140;
}

/* ── Cards ──────────────────────────────────────────────── */
QFrame#card {
    background: #1c1d22;
    border: 1px solid #2a2b31;
    border-radius: 8px;
}
QFrame#toolCard {
    background: #1c1d22;
    border: 1px solid #2a2b31;
    border-radius: 8px;
}
QFrame#toolCard:hover {
    border: 1px solid #4a3f28;
    background: #1f201f;
}
QFrame#activityRow {
    background: transparent;
    border-bottom: 1px solid #25262c;
}
QLabel#cardTitle {
    font-size: 10.5pt;
    font-weight: 600;
    color: #ecebe5;
}
QLabel#statValue {
    font-size: 10.5pt;
    font-weight: 600;
    color: #ecebe5;
}
QLabel#statLabel {
    font-size: 8.5pt;
    color: #7b7a73;
}

/* ── Buttons ────────────────────────────────────────────── */
QPushButton {
    background: #212228;
    color: #dedcd3;
    border: 1px solid #303138;
    border-radius: 6px;
    padding: 6px 14px;
}
QPushButton:hover  { background: #292a31; border-color: #3b3c44; }
QPushButton:pressed { background: #1b1c21; }
QPushButton:disabled { color: #5a5954; background: #191a1f; border-color: #24252b; }

QPushButton#primaryButton {
    background: #d9a441;
    border: 1px solid #e5b55c;
    color: #1c1508;
    font-weight: 600;
    padding: 7px 18px;
}
QPushButton#primaryButton:hover  { background: #e5b55c; }
QPushButton#primaryButton:pressed { background: #c4922f; }
QPushButton#primaryButton:disabled {
    background: #2a261c;
    border-color: #35301f;
    color: #6b6453;
}

QPushButton#dangerButton {
    background: #261719;
    border: 1px solid #3d2226;
    color: #e08a8a;
}
QPushButton#dangerButton:hover { background: #331c20; }
QPushButton#dangerButton:disabled { background: #17181c; border-color: #24252b; color: #5a5954; }

QPushButton#linkButton {
    background: transparent;
    border: none;
    color: #d9a441;
    padding: 3px 4px;
}
QPushButton#linkButton:hover { color: #ecc66f; text-decoration: underline; }

/* ── Inputs ────────────────────────────────────────────── */
QLineEdit, QSpinBox, QComboBox {
    background: #141519;
    border: 1px solid #2e2f36;
    border-radius: 6px;
    padding: 6px 9px;
    color: #ecebe5;
    selection-background-color: #6b5322;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #d9a441; }
QLineEdit::placeholder { color: #5a5954; }

QComboBox QAbstractItemView {
    background: #1c1d22;
    border: 1px solid #2e2f36;
    selection-background-color: #332a16;
    outline: none;
}

QCheckBox { color: #c8c6bd; spacing: 8px; }
QCheckBox::indicator {
    width: 15px; height: 15px;
    border: 1px solid #3b3c44;
    border-radius: 3px;
    background: #141519;
}
QCheckBox::indicator:checked {
    background: #d9a441;
    border-color: #e5b55c;
}

/* ── Tabs ──────────────────────────────────────────────── */
QTabWidget::pane { border: none; top: -1px; }
QTabBar::tab {
    background: transparent;
    color: #8f8e86;
    padding: 6px 12px;
    margin-right: 6px;
    border-bottom: 2px solid transparent;
}
QTabBar::tab:hover { color: #dedcd3; }
QTabBar::tab:selected {
    color: #f0e6d2;
    border-bottom: 2px solid #d9a441;
    font-weight: 600;
}

/* ── Progress ──────────────────────────────────────────── */
QProgressBar {
    background: #141519;
    border: 1px solid #2a2b31;
    border-radius: 4px;
    height: 7px;
    text-align: center;
}
QProgressBar::chunk {
    background: #d9a441;
    border-radius: 3px;
}

/* ── Console ───────────────────────────────────────────── */
QPlainTextEdit#console {
    background: #101115;
    border: 1px solid #23242a;
    border-radius: 6px;
    color: #cfd2c8;
    selection-background-color: #4a3c1d;
    padding: 8px;
}

/* ── Tables ────────────────────────────────────────────── */
QTableWidget {
    background: #16171b;
    border: 1px solid #2a2b31;
    border-radius: 6px;
    gridline-color: #202127;
    alternate-background-color: #191a1f;
    selection-background-color: #2c2517;
    selection-color: #f2f1ec;
}
QHeaderView::section {
    background: #1a1b20;
    color: #8f8e86;
    border: none;
    border-bottom: 1px solid #2a2b31;
    padding: 7px;
    font-weight: 600;
}
QTableWidget::item { padding: 3px; }

/* ── Scrollbars ────────────────────────────────────────── */
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #303138; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #42434b; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #303138; border-radius: 4px; min-width: 30px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }

QToolTip {
    background: #212228;
    color: #ecebe5;
    border: 1px solid #303138;
    padding: 4px 8px;
}
"""


def apply_theme(app: QApplication) -> None:
    """Apply the dark theme to the whole application."""
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLESHEET)
