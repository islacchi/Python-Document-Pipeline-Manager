"""Reusable widgets for the desktop app."""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QPainter,
    QPixmap,
    QTextCursor,
    QTextOption,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QWidget,
)


def app_icon(size: int = 64) -> QIcon:
    """Draw the app icon in memory so no asset files are needed."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#3d6fe0"))
    margin = max(1, size // 32)
    painter.drawRoundedRect(
        margin, margin, size - 2 * margin, size - 2 * margin,
        size * 0.22, size * 0.22,
    )
    painter.setPen(QColor("#ffffff"))
    painter.setFont(QFont("Segoe UI", max(6, int(size * 0.25)), QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "PDF")
    painter.end()
    return QIcon(pixmap)


class StatusChip(QLabel):
    """Small pill showing a state (idle / running / ok / err / warn)."""

    def __init__(
        self, text: str = "Idle", state: str = "idle", parent: QWidget | None = None
    ) -> None:
        super().__init__(text, parent)
        self.setObjectName("statusChip")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_status(text, state)

    def set_status(self, text: str, state: str = "idle") -> None:
        self.setText(text)
        self.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)


class ConsoleView(QPlainTextEdit):
    """Read-only log view that understands console carriage returns.

    Modules print progress lines with ``\\r`` (e.g. ``Scanning: C:\\dir``).
    A plain text box would show every update as a new line, so ``\\r`` is
    handled like a terminal: the current line is replaced.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("console")
        self.setReadOnly(True)
        self.setUndoRedoEnabled(False)
        self.setWordWrapMode(QTextOption.WrapMode.NoWrap)
        self.document().setMaximumBlockCount(20_000)
        self.setPlaceholderText("Run output will appear here…")

        font = QFont("Consolas", 9)
        try:
            if "Cascadia Mono" in QFontDatabase.families():
                font = QFont("Cascadia Mono", 9)
        except Exception:  # noqa: BLE001 - font lookup is best effort
            pass
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)

    def append_text(self, text: str) -> None:
        if not text:
            return
        text = text.replace("\r\n", "\n")
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        for index, part in enumerate(text.split("\r")):
            if index:
                # Carriage return: wipe the line we were on, then overwrite.
                cursor.movePosition(QTextCursor.MoveOperation.End)
                cursor.movePosition(
                    QTextCursor.MoveOperation.StartOfBlock,
                    QTextCursor.MoveMode.KeepAnchor,
                )
                cursor.removeSelectedText()
            if part:
                cursor.insertText(part)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()


class PathPicker(QWidget):
    """Line edit plus a Browse… button for a file or folder path."""

    def __init__(
        self,
        kind: str = "dir",
        placeholder: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.kind = kind

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder)
        self.edit.setClearButtonEnabled(True)

        self.browse = QPushButton("Browse…")
        self.browse.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browse.clicked.connect(self._browse)

        layout.addWidget(self.edit, 1)
        layout.addWidget(self.browse)

    def _browse(self) -> None:
        start = self.edit.text().strip() or os.path.expanduser("~")
        if self.kind == "file":
            path, _ = QFileDialog.getOpenFileName(
                self,
                "Choose a file",
                start,
                "Executables (*.exe);;All files (*.*)",
            )
        else:
            path = QFileDialog.getExistingDirectory(self, "Choose a folder", start)
        if path:
            self.edit.setText(os.path.normpath(path))

    def value(self) -> str:
        return self.edit.text().strip()

    def set_value(self, value: str) -> None:
        self.edit.setText(value or "")
