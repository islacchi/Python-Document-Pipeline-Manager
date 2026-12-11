"""Main window: sidebar navigation plus a stacked set of pages."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, Qt, QThreadPool
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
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
from app.tools import TOOL_BY_ID, TOOLS
from app.widgets import StatusChip, app_icon


class MainWindow(QMainWindow):
    def __init__(self, db: HistoryDB) -> None:
        super().__init__()
        self.db = db
        self.controller = RunController(db, self)
        self._pages: dict[str, QWidget] = {}
        self._nav_buttons: dict[str, QPushButton] = {}

        self.setWindowTitle("PDF Processing Toolkit")
        self.setWindowIcon(app_icon())
        self.resize(1200, 800)
        self.setMinimumSize(1000, 660)
        saved_geometry = self.db.get_pref("ui.window_geometry")
        if saved_geometry:
            self.restoreGeometry(QByteArray.fromBase64(saved_geometry.encode()))

        self._build()
        self._connect()

    # ── construction ─────────────────────────────────────────────────────
    def _build(self) -> None:
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()
        layout.addWidget(self._build_sidebar())

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        right_layout.addWidget(self.stack, 1)
        right_layout.addWidget(self._build_task_bar())

        layout.addWidget(right, 1)
        self.setCentralWidget(central)
        self._nav_buttons["home"].setChecked(True)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(238)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 24, 16, 18)
        side.setSpacing(3)

        # brand row
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(app_icon(38).pixmap(38, 38))
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        app_title = QLabel("PDF Toolkit")
        app_title.setObjectName("appTitle")
        app_subtitle = QLabel("Document pipeline")
        app_subtitle.setObjectName("appSubtitle")
        brand_text.addWidget(app_title)
        brand_text.addWidget(app_subtitle)
        brand_row.addWidget(logo)
        brand_row.addLayout(brand_text, 1)
        side.addLayout(brand_row)

        # pages
        self.home_page = HomePage(self.db)
        tool_pages = {
            tool.id: ToolPage(tool, self.db, self.controller) for tool in TOOLS
        }
        self.history_page = HistoryPage(self.db)
        self.settings_page = SettingsPage()

        sections: list[tuple[str, list[tuple[str, str, QWidget]]]] = [
            (
                "Workspace",
                [
                    ("home", "Overview", self.home_page),
                    ("scanner", "Scan PDFs", tool_pages["scanner"]),
                    ("brand", "Brand Reader", tool_pages["brand"]),
                    ("printer", "Batch Print", tool_pages["printer"]),
                ],
            ),
            ("Library", [("history", "History", self.history_page)]),
            ("System", [("settings", "Settings", self.settings_page)]),
        ]

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for section_name, entries in sections:
            section_label = QLabel(section_name.upper())
            section_label.setObjectName("navSection")
            side.addSpacing(16)
            side.addWidget(section_label)
            side.addSpacing(2)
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
        footer = QLabel(f"v{__version__}  ·  local-first")
        footer.setObjectName("sidebarFooter")
        side.addWidget(footer)
        return sidebar

    def _build_task_bar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("taskBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(10)

        self.task_chip = StatusChip("Idle")
        self.task_label = QLabel("Ready")
        self.task_label.setObjectName("taskText")
        self.task_stop = QPushButton("Stop task")
        self.task_stop.setObjectName("dangerButton")
        self.task_stop.setVisible(False)
        self.task_stop.clicked.connect(self._stop_active)

        layout.addWidget(self.task_chip)
        layout.addWidget(self.task_label)
        layout.addStretch(1)
        layout.addWidget(self.task_stop)
        return bar

    def _connect(self) -> None:
        self.home_page.navigate.connect(self.navigate)
        self.settings_page.saved.connect(self._on_settings_saved)
        self.controller.finished.connect(self._on_run_finished)
        self.controller.busyChanged.connect(self._on_busy)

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

    def _on_busy(self, busy: bool) -> None:
        if busy:
            tool = TOOL_BY_ID.get(self.controller.current_tool or "")
            self.task_chip.set_status("Running", "running")
            self.task_label.setText(
                f"{tool.title if tool else 'Task'} is running…"
            )
            self.task_stop.setVisible(True)
        else:
            self.task_chip.set_status("Idle", "idle")
            self.task_label.setText("Ready")
            self.task_stop.setVisible(False)

    def _on_run_finished(self, tool: str, status: str, summary: str, log_path: str) -> None:
        state = {"success": "ok", "failed": "err", "stopped": "warn"}.get(
            status, "idle"
        )
        label = {
            "success": "Completed",
            "failed": "Failed",
            "stopped": "Stopped",
        }.get(status, status.title())
        tool_spec = TOOL_BY_ID.get(tool)
        tool_title = tool_spec.title if tool_spec else tool
        self.task_chip.set_status(label, state)
        self.task_label.setText(f"{tool_title} · {summary or 'finished'}")

        self.home_page.refresh()
        self.history_page.refresh()

    def _stop_active(self) -> None:
        if not self.controller.busy:
            return
        answer = QMessageBox.question(
            self,
            "Stop task",
            "Stop the running task?\n\n"
            "Work that already finished is kept, but the current file may be "
            "left half-done.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.controller.request_stop()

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
        self.db.set_pref(
            "ui.window_geometry",
            bytes(self.saveGeometry().toBase64()).decode("ascii"),
        )
        event.accept()
