"""One page per pipeline tool (scanner, brand reader, batch printer)."""

from __future__ import annotations

import os
import time

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import config
from app.controller import RunController
from app.database import HistoryDB
from app.tools import ToolSpec, probe_module
from app.widgets import ConsoleView, PathPicker, StatusChip


class ToolPage(QWidget):
    """Form + run controls + live console for a single pipeline tool."""

    def __init__(
        self,
        spec: ToolSpec,
        db: HistoryDB,
        controller: RunController,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.spec = spec
        self.db = db
        self.controller = controller
        self._pickers: dict[str, PathPicker] = {}
        self._log_path = ""
        self._build()
        self._connect()

    # ── construction ─────────────────────────────────────────────────────
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(16)

        # header
        header = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(4)
        title = QLabel(self.spec.title)
        title.setObjectName("pageTitle")
        subtitle = QLabel(self.spec.description)
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        heading.addWidget(title)
        heading.addWidget(subtitle)
        self.status = StatusChip("Ready")
        header.addLayout(heading, 1)
        header.addWidget(self.status, 0)
        # Keep the chip at the top, next to the title.
        header.setAlignment(self.status, Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)

        # ── inputs card ──
        form = QFrame()
        form.setObjectName("card")
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(20, 18, 20, 18)
        form_layout.setSpacing(10)

        for field in self.spec.fields:
            label = QLabel(field.label)
            label.setObjectName("fieldLabel")
            picker = PathPicker(kind=field.kind, placeholder=field.placeholder)

            initial = ""
            if field.config_key:
                initial = str(getattr(config, field.config_key, "") or "")
            initial = self.db.get_pref(f"{self.spec.id}.{field.key}", initial)
            picker.set_value(initial)

            self._pickers[field.key] = picker
            form_layout.addWidget(label)
            form_layout.addWidget(picker)

        self.dry_run: QCheckBox | None = None
        if self.spec.id == "scanner":
            self.dry_run = QCheckBox(
                "Preview only — match files without copying or moving them"
            )
            form_layout.addWidget(self.dry_run)

        self.dep_label = QLabel("")
        self.dep_label.setObjectName("mutedLabel")
        self.dep_label.setWordWrap(True)
        self.dep_label.setVisible(False)
        form_layout.addWidget(self.dep_label)

        self.info_label = QLabel(self._info_text())
        self.info_label.setObjectName("mutedLabel")
        self.info_label.setWordWrap(True)
        form_layout.addWidget(self.info_label)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        self.run_btn = QPushButton(self.spec.action)
        self.run_btn.setObjectName("primaryButton")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("dangerButton")
        self.stop_btn.setEnabled(False)
        self.open_btn = QPushButton("Open folder")
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(200)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        controls.addWidget(self.run_btn)
        controls.addWidget(self.stop_btn)
        controls.addWidget(self.open_btn)
        controls.addStretch(1)
        controls.addWidget(self.progress)
        form_layout.addLayout(controls)
        root.addWidget(form)

        # ── console card ──
        log_card = QFrame()
        log_card.setObjectName("card")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(16, 12, 16, 16)
        log_layout.setSpacing(8)

        log_head = QHBoxLayout()
        log_title = QLabel("Live output")
        log_title.setObjectName("fieldLabel")
        self.open_log_btn = QPushButton("Open log")
        self.open_log_btn.setObjectName("linkButton")
        self.open_log_btn.setEnabled(False)
        copy_btn = QPushButton("Copy")
        copy_btn.setObjectName("linkButton")
        copy_btn.clicked.connect(
            lambda: QApplication.clipboard().setText(self.console.toPlainText())
        )
        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("linkButton")
        clear_btn.clicked.connect(lambda: self.console.clear())
        log_head.addWidget(log_title)
        log_head.addStretch(1)
        log_head.addWidget(self.open_log_btn)
        log_head.addWidget(copy_btn)
        log_head.addWidget(clear_btn)
        log_layout.addLayout(log_head)

        self.console = ConsoleView()
        log_layout.addWidget(self.console, 1)
        root.addWidget(log_card, 1)

        # dependency probe
        error = probe_module(self.spec.module)
        if error:
            self.dep_label.setText(
                f"⚠  This tool cannot start yet: {error}. "
                "Install the required packages and restart the app."
            )
            self.dep_label.setStyleSheet("color: #f5b84b;")
            self.dep_label.setVisible(True)

    def _connect(self) -> None:
        self.run_btn.clicked.connect(self._run)
        self.stop_btn.clicked.connect(self._stop)
        self.open_btn.clicked.connect(self._open_folder)
        self.open_log_btn.clicked.connect(self._open_log)
        self.controller.output.connect(self._on_output)
        self.controller.progress.connect(self._on_progress)
        self.controller.finished.connect(self._on_finished)
        self.controller.busyChanged.connect(self._on_busy)

    # ── helpers ──────────────────────────────────────────────────────────
    def _info_text(self) -> str:
        if self.spec.id == "scanner":
            mode = "MOVE" if config.MOVE_FILES else "COPY"
            return (
                f"Mode: {mode}  ·  match threshold: {config.MATCH_THRESHOLD}  ·  "
                f"{config.MAX_WORKERS} workers  ·  OCR "
                f"{'enabled' if self._ocr_available() else 'optional'}"
            )
        if self.spec.id == "brand":
            return (
                f"Report: {config.BRAND_LOG_FILE}  ·  {config.MAX_WORKERS} workers  ·  "
                "unchanged PDFs are served from the cache"
            )
        if self.spec.id == "printer":
            return (
                f"Printer: {config.PRINTER_NAME}  ·  pages "
                f"{config.PRINT_FIRST_PAGE}-{config.PRINT_LAST_PAGE}  ·  "
                f"{config.MAX_ACTIVE_JOBS} spooler slot(s)"
            )
        return ""

    @staticmethod
    def _ocr_available() -> bool:
        try:
            import pdf2image  # noqa: F401
            import pytesseract  # noqa: F401
        except ImportError:
            return False
        return True

    def refresh_config(self) -> None:
        """Re-read config after the settings page saved changes."""
        self.info_label.setText(self._info_text())

    def _set_status(self, text: str, state: str = "idle") -> None:
        self.status.set_status(text, state)

    def _values(self) -> dict[str, str]:
        values = {key: picker.value() for key, picker in self._pickers.items()}
        if self.dry_run is not None and self.dry_run.isChecked():
            values["dry_run"] = "1"
        return values

    # ── actions ──────────────────────────────────────────────────────────
    def _run(self) -> None:
        values = self._values()

        for field in self.spec.fields:
            value = values[field.key]
            if field.required and not value:
                QMessageBox.warning(
                    self, "Missing path", f"Please choose: {field.label}"
                )
                return
            if not value or field.kind != "dir":
                continue
            if field.key == "dest_folder":
                if os.path.exists(value) and not os.path.isdir(value):
                    QMessageBox.warning(
                        self, "Invalid destination",
                        f"Not a folder:\n{value}",
                    )
                    return
            elif not os.path.isdir(value):
                QMessageBox.warning(
                    self, "Folder not found", f"This folder does not exist:\n{value}"
                )
                return

        for field in self.spec.fields:
            value = values.get(field.key)
            if value:
                self.db.set_pref(f"{self.spec.id}.{field.key}", value)

        self.console.append_text(
            f"\n{'=' * 64}\n"
            f"{self.spec.title}  ·  {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"{'=' * 64}\n"
        )
        self._log_path = ""
        self.open_log_btn.setEnabled(False)
        self._set_status("Starting…", "warn")

        started = self.controller.start(
            self.spec.id,
            values,
            {"fields": values},
        )
        if not started:
            self._set_status("Another task is already running.", "warn")

    def _stop(self) -> None:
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
            self._set_status("Stopping…", "warn")
            self.controller.request_stop()

    def _open_folder(self) -> None:
        for value in reversed(list(self._values().values())):
            if value and os.path.isdir(value):
                QDesktopServices.openUrl(QUrl.fromLocalFile(value))
                return
        QMessageBox.information(self, "Nothing to open", "Choose a folder first.")

    def _open_log(self) -> None:
        if self._log_path and os.path.isfile(self._log_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._log_path))

    # ── controller signals ──────────────────────────────────────────────
    def _on_output(self, text: str) -> None:
        if self.controller.current_tool == self.spec.id:
            self.console.append_text(text)

    def _on_progress(self, value: int) -> None:
        if (
            self.controller.current_tool == self.spec.id
            and self.spec.progress_mode == "percent"
        ):
            self.progress.setRange(0, 100)
            self.progress.setValue(value)
            self._set_status(f"Running · {value}%", "running")

    def _on_busy(self, busy: bool) -> None:
        active = busy and self.controller.current_tool == self.spec.id
        self.run_btn.setEnabled(not busy)
        self.stop_btn.setEnabled(active)
        if active:
            if self.spec.progress_mode == "percent":
                self.progress.setRange(0, 100)
            else:
                self.progress.setRange(0, 0)  # busy indicator
            self._set_status("Running…", "running")
        elif not busy:
            if self.progress.maximum() == 0:
                self.progress.setRange(0, 100)
                self.progress.setValue(0)

    def _on_finished(
        self, tool: str, status: str, summary: str, log_path: str
    ) -> None:
        if tool != self.spec.id:
            return

        self._log_path = log_path
        self.open_log_btn.setEnabled(bool(log_path and os.path.isfile(log_path)))

        if status == "success":
            self._set_status("Finished", "ok")
            if self.spec.progress_mode == "percent":
                self.progress.setRange(0, 100)
                self.progress.setValue(100)
            self.console.append_text("\n── Run finished ──\n")
        elif status == "stopped":
            self._set_status("Stopped", "warn")
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
            self.console.append_text("\n── Run stopped by user ──\n")
        else:
            self._set_status("Failed", "err")
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
            self.console.append_text(
                f"\n── Run failed: {summary or 'see output above'} ──\n"
            )
