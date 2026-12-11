"""Run history page, backed by the SQLite database."""

from __future__ import annotations

import json
import os

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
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

_STATUS_COLORS = {
    "success": QColor("#34d399"),
    "failed": QColor("#f87171"),
    "stopped": QColor("#fbbf24"),
    "running": QColor("#6f9dff"),
}


class HistoryPage(QWidget):
    def __init__(self, db: HistoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db
        self._runs: list[dict] = []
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

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._show_selected)
        root.addWidget(self.table, 3)

        self.details = QPlainTextEdit()
        self.details.setObjectName("console")
        self.details.setReadOnly(True)
        self.details.setFont(QFont("Consolas", 9))
        self.details.setPlaceholderText("Select a run to see its details.")
        root.addWidget(self.details, 1)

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

        self._open_log_path = ""

    # ── data ─────────────────────────────────────────────────────────────
    def refresh(self) -> None:
        self._runs = self.db.list_runs()
        self.table.setRowCount(len(self._runs))

        for row, run in enumerate(self._runs):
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
                        _STATUS_COLORS.get(
                            run["status"], QColor("#8b95a8")
                        )
                    )
                self.table.setItem(row, column, item)

        if self._runs:
            self.table.selectRow(0)
        else:
            self.details.clear()
            self.open_log_btn.setEnabled(False)
            self._open_log_path = ""

    def _show_selected(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        index = rows[0].row()
        if not (0 <= index < len(self._runs)):
            return
        run = self._runs[index]

        try:
            params = json.loads(run["params"])
        except (TypeError, ValueError):
            params = run["params"]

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
