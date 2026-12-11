"""Run history page, backed by the SQLite database."""

from __future__ import annotations

import json
import os

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.database import HistoryDB
from app.tools import TOOL_BY_ID
from app.widgets import StatusChip

_STATUS_COLORS = {
    "success": QColor("#3ddc97"),
    "failed": QColor("#ff6b81"),
    "stopped": QColor("#f5b84b"),
    "running": QColor("#7fa8ff"),
}

_CHIP_STATES = {
    "success": ("Success", "ok"),
    "failed": ("Failed", "err"),
    "stopped": ("Stopped", "warn"),
    "running": ("Running", "running"),
}


class HistoryPage(QWidget):
    def __init__(self, db: HistoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db
        self._runs: list[dict] = []
        self._visible_runs: list[dict] = []
        self._open_log_path = ""
        self._build()
        self.refresh()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(14)

        title = QLabel("History")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Every run is stored locally in a small SQLite database, "
            "together with its inputs and log file."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        # ── filters ──
        filters = QHBoxLayout()
        filters.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter by tool, input or summary…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._apply_filter)

        self.filter_combo = QComboBox()
        for label, value in (
            ("All statuses", None),
            ("Success", "success"),
            ("Failed", "failed"),
            ("Stopped", "stopped"),
            ("Running", "running"),
        ):
            self.filter_combo.addItem(label, value)
        self.filter_combo.currentIndexChanged.connect(self._apply_filter)

        self.count_label = QLabel("")
        self.count_label.setObjectName("mutedLabel")

        filters.addWidget(self.search, 1)
        filters.addWidget(self.filter_combo)
        filters.addWidget(self.count_label)
        root.addLayout(filters)

        # ── table ──
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Started", "Tool", "Status", "Summary"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._show_selected)
        root.addWidget(self.table, 3)

        # ── details ──
        details_head = QHBoxLayout()
        details_title = QLabel("Run details")
        details_title.setObjectName("sectionTitle")
        self.detail_chip = StatusChip("No run selected")
        details_head.addWidget(details_title)
        details_head.addStretch(1)
        details_head.addWidget(self.detail_chip)
        root.addLayout(details_head)

        self.details = QPlainTextEdit()
        self.details.setObjectName("console")
        self.details.setReadOnly(True)
        self.details.setFont(QFont("Consolas", 9))
        self.details.setPlaceholderText("Select a run to see its details.")
        root.addWidget(self.details, 1)

        # ── actions ──
        buttons = QHBoxLayout()
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh)
        self.open_log_btn = QPushButton("Open log")
        self.open_log_btn.setEnabled(False)
        self.open_log_btn.clicked.connect(self._open_log)
        open_folder_btn = QPushButton("Open log folder")
        open_folder_btn.clicked.connect(self._open_log_folder)
        clear_btn = QPushButton("Clear history")
        clear_btn.clicked.connect(self._clear)

        buttons.addWidget(refresh_btn)
        buttons.addWidget(self.open_log_btn)
        buttons.addWidget(open_folder_btn)
        buttons.addStretch(1)
        buttons.addWidget(clear_btn)
        root.addLayout(buttons)

    # ── data ─────────────────────────────────────────────────────────────
    def refresh(self) -> None:
        self._runs = self.db.list_runs()
        self._apply_filter()

    def _apply_filter(self) -> None:
        status = self.filter_combo.currentData()
        query = self.search.text().strip().lower()

        def matches(run: dict) -> bool:
            if status and run["status"] != status:
                return False
            if not query:
                return True
            tool = TOOL_BY_ID.get(run["tool"])
            haystack = " ".join(
                [
                    tool.title if tool else run["tool"],
                    run["summary"] or "",
                    run["params"] or "",
                ]
            ).lower()
            return query in haystack

        self._visible_runs = [run for run in self._runs if matches(run)]
        self._populate()
        self.count_label.setText(
            f"{len(self._visible_runs)} of {len(self._runs)} runs"
        )

    def _populate(self) -> None:
        self.table.setRowCount(len(self._visible_runs))

        for row, run in enumerate(self._visible_runs):
            tool = TOOL_BY_ID.get(run["tool"])
            values = [
                run["started_at"],
                tool.title if tool else run["tool"],
                run["status"].title(),
                run["summary"],
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 2:
                    item.setForeground(
                        _STATUS_COLORS.get(run["status"], QColor("#8a95a9"))
                    )
                self.table.setItem(row, column, item)

        if self._visible_runs:
            self.table.selectRow(0)
        else:
            self.details.clear()
            self.detail_chip.set_status("No run selected")
            self.open_log_btn.setEnabled(False)
            self._open_log_path = ""

    def _show_selected(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        index = rows[0].row()
        if not (0 <= index < len(self._visible_runs)):
            return
        run = self._visible_runs[index]

        try:
            params = json.loads(run["params"])
        except (TypeError, ValueError):
            params = run["params"]

        chip_text, chip_state = _CHIP_STATES.get(
            run["status"], (run["status"].title(), "idle")
        )
        self.detail_chip.set_status(chip_text, chip_state)

        self._open_log_path = run["log_path"]
        self.open_log_btn.setEnabled(
            bool(run["log_path"] and os.path.isfile(run["log_path"]))
        )
        self.details.setPlainText(
            "\n".join(
                [
                    f"Tool     : {run['tool']}",
                    f"Started  : {run['started_at']}",
                    f"Finished : {run['finished_at'] or '—'}",
                    f"Status   : {run['status']}",
                    "",
                    "Inputs:",
                    json.dumps(params, indent=2, ensure_ascii=False)
                    if isinstance(params, dict)
                    else str(params),
                    "",
                    f"Summary  : {run['summary'] or '—'}",
                    f"Log file : {run['log_path'] or '—'}",
                ]
            )
        )

    # ── actions ─────────────────────────────────────────────────────────
    def _open_log(self) -> None:
        if self._open_log_path and os.path.isfile(self._open_log_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._open_log_path))

    def _open_log_folder(self) -> None:
        if self._open_log_path:
            folder = os.path.dirname(self._open_log_path)
            if os.path.isdir(folder):
                QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def _clear(self) -> None:
        if not self._runs:
            return
        answer = QMessageBox.question(
            self,
            "Clear history",
            "Delete all run history?\n\nLog files on disk are kept.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.db.clear_runs()
            self.refresh()
