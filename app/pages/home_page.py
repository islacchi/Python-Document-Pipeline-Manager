"""Overview page: tool cards and the latest activity."""

from __future__ import annotations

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

_STATUS_ICONS = {
    "success": "✓",
    "failed": "✗",
    "stopped": "■",
    "running": "…",
}


class HomePage(QWidget):
    navigate = Signal(str)

    def __init__(self, db: HistoryDB, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db
        self._recent_layout: QVBoxLayout | None = None
        self._build()
        self.refresh()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(18)

        title = QLabel("PDF Processing Toolkit")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "A local-first pipeline for certificate and regulatory PDFs. "
            "Everything runs on this machine."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        # ── tool cards ──
        tools_row = QHBoxLayout()
        tools_row.setSpacing(14)
        for tool in TOOLS:
            card = QFrame()
            card.setObjectName("toolCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 16, 18, 16)
            card_layout.setSpacing(8)

            name = QLabel(tool.title)
            name.setObjectName("cardTitle")
            blurb = QLabel(_BLURBS.get(tool.id, tool.short))
            blurb.setObjectName("mutedLabel")
            blurb.setWordWrap(True)

            open_btn = QPushButton("Open")
            open_btn.clicked.connect(
                lambda _checked=False, tool_id=tool.id: self.navigate.emit(tool_id)
            )

            card_layout.addWidget(name)
            card_layout.addWidget(blurb)
            card_layout.addStretch(1)
            card_layout.addWidget(open_btn, 0, Qt.AlignmentFlag.AlignRight)
            tools_row.addWidget(card, 1)
        root.addLayout(tools_row)

        # ── recent activity ──
        recent_card = QFrame()
        recent_card.setObjectName("card")
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(20, 16, 20, 16)
        recent_layout.setSpacing(8)

        head = QHBoxLayout()
        heading = QLabel("Recent activity")
        heading.setObjectName("sectionTitle")
        view_all = QPushButton("View history")
        view_all.setObjectName("linkButton")
        view_all.clicked.connect(lambda: self.navigate.emit("history"))
        head.addWidget(heading)
        head.addStretch(1)
        head.addWidget(view_all)
        recent_layout.addLayout(head)

        self._recent_layout = QVBoxLayout()
        self._recent_layout.setSpacing(6)
        recent_layout.addLayout(self._recent_layout)
        root.addWidget(recent_card, 1)

    # ── data ─────────────────────────────────────────────────────────────
    def refresh(self) -> None:
        if self._recent_layout is None:
            return
        while self._recent_layout.count():
            item = self._recent_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        runs = self.db.list_runs(5)
        if not runs:
            empty = QLabel("No runs yet. Open a tool above to get started.")
            empty.setObjectName("mutedLabel")
            self._recent_layout.addWidget(empty)
            return

        for run in runs:
            tool = TOOL_BY_ID.get(run["tool"])
            tool_name = tool.title if tool else run["tool"]
            status = run["status"]
            icon = _STATUS_ICONS.get(status, "•")

            row = QLabel(
                f"{icon}   {tool_name}   ·   {run['started_at']}"
                + (f"   ·   {run['summary']}" if run["summary"] else "")
            )
            row.setObjectName("mutedLabel")
            row.setWordWrap(True)
            self._recent_layout.addWidget(row)
