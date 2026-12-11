"""Overview page: tool launcher, recent activity and quick stats."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.database import HistoryDB
from app.tools import TOOL_BY_ID, TOOLS

_BLURBS = {
    "scanner": "Find matching certificate PDFs across a drive and copy them.",
    "brand": "Pull brand and registration fields into a formatted Excel report.",
    "printer": "Send PDFs to the printer in natural order with live status.",
}

_STATUS_STYLES = {
    "success": ("Success", "#8fc79a"),
    "failed": ("Failed", "#e08a8a"),
    "stopped": ("Stopped", "#e0b45c"),
    "running": ("Running", "#93b4d8"),
}


def _short_date(timestamp: str) -> str:
    try:
        return datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S").strftime(
            "%b %d · %H:%M"
        )
    except (TypeError, ValueError):
        return timestamp or "—"


class HomePage(QWidget):
    navigate = Signal(str)

    def __init__(self, db: HistoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db
        self._recent_layout: QVBoxLayout | None = None
        self._stat_values: dict[str, QLabel] = {}
        self._build()
        self.refresh()

    # ── construction ─────────────────────────────────────────────────────
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 26)
        root.setSpacing(16)

        # header
        header = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(3)
        title = QLabel("Overview")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Document pipeline for certificate PDFs — everything runs on this machine."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        heading.addWidget(title)
        heading.addWidget(subtitle)

        local_note = QLabel("●  local-first")
        local_note.setStyleSheet("color: #8fc79a; font-size: 8.5pt;")
        header.addLayout(heading, 1)
        header.addWidget(local_note, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)

        # tool launcher
        tools_row = QHBoxLayout()
        tools_row.setSpacing(12)
        for tool in TOOLS:
            tools_row.addWidget(self._build_tool_card(tool), 1)
        root.addLayout(tools_row)

        # recent activity + glance
        bottom = QHBoxLayout()
        bottom.setSpacing(12)
        bottom.addWidget(self._build_recent_card(), 2)
        bottom.addWidget(self._build_glance_card(), 1)
        root.addLayout(bottom, 1)

    def _build_tool_card(self, tool) -> QWidget:
        card = QFrame()
        card.setObjectName("toolCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(5)

        top = QHBoxLayout()
        name = QLabel(tool.title)
        name.setObjectName("cardTitle")
        open_btn = QPushButton("Open →")
        open_btn.setObjectName("linkButton")
        open_btn.clicked.connect(
            lambda _checked=False, tool_id=tool.id: self.navigate.emit(tool_id)
        )
        top.addWidget(name)
        top.addStretch(1)
        top.addWidget(open_btn)

        blurb = QLabel(_BLURBS.get(tool.id, tool.short))
        blurb.setObjectName("mutedLabel")
        blurb.setWordWrap(True)

        layout.addLayout(top)
        layout.addWidget(blurb)
        layout.addStretch(1)
        return card

    def _build_recent_card(self) -> QWidget:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 10)
        layout.setSpacing(4)

        head = QHBoxLayout()
        heading = QLabel("Recent activity")
        heading.setObjectName("sectionTitle")
        view_all = QPushButton("View history")
        view_all.setObjectName("linkButton")
        view_all.clicked.connect(lambda: self.navigate.emit("history"))
        head.addWidget(heading)
        head.addStretch(1)
        head.addWidget(view_all)
        layout.addLayout(head)
        layout.addSpacing(2)

        self._recent_layout = QVBoxLayout()
        self._recent_layout.setSpacing(0)
        layout.addLayout(self._recent_layout)
        layout.addStretch(1)
        return card

    def _build_glance_card(self) -> QWidget:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(6)

        heading = QLabel("At a glance")
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)
        layout.addSpacing(4)

        for key, label in (
            ("runs", "Total runs"),
            ("ok", "Succeeded"),
            ("failed", "Failed"),
            ("last", "Last activity"),
        ):
            row = QHBoxLayout()
            caption = QLabel(label)
            caption.setObjectName("statLabel")
            value = QLabel("0")
            value.setObjectName("statValue")
            value.setAlignment(Qt.AlignmentFlag.AlignRight)
            row.addWidget(caption)
            row.addStretch(1)
            row.addWidget(value)
            layout.addLayout(row)
            self._stat_values[key] = value

        layout.addSpacing(6)
        note = QLabel(
            "History, settings and log files stay in your user folder "
            "(%APPDATA%\\PDFToolkit)."
        )
        note.setObjectName("mutedLabel")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)
        return card

    # ── data ─────────────────────────────────────────────────────────────
    def refresh(self) -> None:
        runs = self.db.list_runs(1000)

        self._stat_values["runs"].setText(str(len(runs)))
        self._stat_values["ok"].setText(
            str(sum(1 for run in runs if run["status"] == "success"))
        )
        self._stat_values["failed"].setText(
            str(sum(1 for run in runs if run["status"] == "failed"))
        )
        self._stat_values["last"].setText(
            _short_date(runs[0]["started_at"]) if runs else "—"
        )

        if self._recent_layout is None:
            return
        while self._recent_layout.count():
            item = self._recent_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if not runs:
            empty = QLabel("No runs yet. Open a tool above to get started.")
            empty.setObjectName("mutedLabel")
            empty.setContentsMargins(0, 18, 0, 18)
            self._recent_layout.addWidget(empty)
            return

        for run in runs[:6]:
            self._recent_layout.addWidget(self._activity_row(run))

    def _activity_row(self, run: dict) -> QWidget:
        row = QFrame()
        row.setObjectName("activityRow")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 7, 0, 7)
        layout.setSpacing(10)

        tool = TOOL_BY_ID.get(run["tool"])
        tool_name = tool.title if tool else run["tool"]
        status_text, status_color = _STATUS_STYLES.get(
            run["status"], (run["status"].title(), "#8f8e86")
        )

        status = QLabel(status_text)
        status.setMinimumWidth(58)
        status.setStyleSheet(f"color: {status_color}; font-size: 8.5pt;")
        name = QLabel(tool_name)
        name.setStyleSheet("color: #c8c6bd; font-weight: 600;")
        when = QLabel(run["started_at"])
        when.setObjectName("mutedLabel")
        summary = QLabel(run["summary"] or "")
        summary.setObjectName("mutedLabel")

        layout.addWidget(status)
        layout.addWidget(name)
        layout.addWidget(when)
        layout.addStretch(1)
        layout.addWidget(summary)
        return row
