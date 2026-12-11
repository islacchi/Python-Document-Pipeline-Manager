"""Main window: sidebar navigation plus a stacked set of pages."""

from __future__ import annotations

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from app.controller import RunController
from app.database import HistoryDB
from app.pages.history_page import HistoryPage
from app.pages.home_page import HomePage
from app.pages.settings_page import SettingsPage
from app.pages.tool_page import ToolPage
from app.tools import TOOLS


def _app_icon() -> QIcon:
    """Draw a small in-memory icon so the app needs no asset files."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#3d6fe0"))
    painter.drawRoundedRect(2, 2, 60, 60, 14, 14)
    painter.setPen(QColor("#ffffff"))
    painter.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "PDF")
    painter.end()
    return QIcon(pixmap)


class MainWindow(QMainWindow):
    def __init__(self, db: HistoryDB) -> None:
        super().__init__()
        self.db = db
        self.controller = RunController(db, self)
        self._pages: dict[str, QWidget] = {}
        self._nav_buttons: dict[str, QPushButton] = {}

        self.setWindowTitle("PDF Processing Toolkit")
        self.setWindowIcon(_app_icon())
        self.resize(1180, 780)
        self.setMinimumSize(980, 640)

        self._build()
        self._connect()

    # ── construction ─────────────────────────────────────────────────────
    def _build(self) -> None:
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── sidebar ──
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(236)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(18, 26, 18, 18)
        side.setSpacing(4)

        app_title = QLabel("PDF Toolkit")
        app_title.setObjectName("appTitle")
        app_subtitle = QLabel("Document pipeline")
        app_subtitle.setObjectName("appSubtitle")
        side.addWidget(app_title)
        side.addWidget(app_subtitle)
        side.addSpacing(22)

        # ── pages ──
        self.stack = QStackedWidget()
        self.home_page = HomePage(self.db)
        tool_pages = {
            tool.id: ToolPage(tool, self.db, self.controller) for tool in TOOLS
        }
        self.history_page = HistoryPage(self.db)
        self.settings_page = SettingsPage()

        entries: list[tuple[str, str, QWidget]] = [
            ("home", "Overview", self.home_page),
            ("scanner", "Scan PDFs", tool_pages["scanner"]),
            ("brand", "Brand Reader", tool_pages["brand"]),
            ("printer", "Batch Print", tool_pages["printer"]),
            ("history", "History", self.history_page),
            ("settings", "Settings", self.settings_page),
        ]

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for page_id, label, page in entries:
            button = QPushButton(label)
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda _checked=False, pid=page_id: self.navigate(pid)
            )
            self._nav_group.addButton(button)
            side.addWidget(button)

            self.stack.addWidget(page)
            self._pages[page_id] = page
            self._nav_buttons[page_id] = button

        side.addStretch(1)
        footer = QLabel(f"v{__version__}  ·  runs locally")
        footer.setObjectName("sidebarFooter")
        side.addWidget(footer)

        layout.addWidget(sidebar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self._nav_buttons["home"].setChecked(True)

    def _connect(self) -> None:
        self.home_page.navigate.connect(self.navigate)
        self.settings_page.saved.connect(self._on_settings_saved)
        self.controller.finished.connect(self._on_run_finished)

    # ── navigation ──────────────────────────────────────────────────────
    def navigate(self, page_id: str) -> None:
        page = self._pages.get(page_id)
        if page is None:
            return
        self.stack.setCurrentWidget(page)
        button = self._nav_buttons.get(page_id)
        if button is not None:
            button.setChecked(True)
        if page_id == "home":
            self.home_page.refresh()
        elif page_id == "history":
            self.history_page.refresh()

    # ── events ──────────────────────────────────────────────────────────
    def _on_settings_saved(self) -> None:
        for page in self._pages.values():
            if isinstance(page, ToolPage):
                page.refresh_config()

    def _on_run_finished(self, *args) -> None:  # noqa: ARG002 - signal payload
        self.home_page.refresh()
        self.history_page.refresh()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if self.controller.busy:
            answer = QMessageBox.question(
                self,
                "Task running",
                "A task is still running. Stop it and quit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.controller.request_stop()
            QThreadPool.globalInstance().waitForDone(5000)
        event.accept()
