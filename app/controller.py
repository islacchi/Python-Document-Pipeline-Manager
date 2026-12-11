"""Coordinates pipeline runs: one at a time, in the background."""

from __future__ import annotations

import os
import time

from PySide6.QtCore import QObject, QThreadPool, Signal

from app.database import HistoryDB, logs_dir
from app.tools import make_call
from app.worker import ToolWorker


class RunController(QObject):
    """Owns the active worker and relays its signals to the UI."""

    output = Signal(str)
    progress = Signal(int)
    started = Signal(str)
    finished = Signal(str, str, str, str)  # tool id, status, summary, log path
    busyChanged = Signal(bool)

    def __init__(self, db: HistoryDB, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._db = db
        self._pool = QThreadPool.globalInstance()
        self._worker: ToolWorker | None = None
        self._run_id: int | None = None
        self._tool: str | None = None
        self._log_path = ""
        self._busy = False

    # ── state ─────────────────────────────────────────────────────────────
    @property
    def busy(self) -> bool:
        return self._busy

    @property
    def current_tool(self) -> str | None:
        return self._tool

    # ── lifecycle ─────────────────────────────────────────────────────────
    def start(self, tool_id: str, values: dict[str, str], params: dict) -> bool:
        if self._busy:
            return False

        self._log_path = os.path.join(
            logs_dir(), f"{time.strftime('%Y%m%d-%H%M%S')}_{tool_id}.log"
        )
        self._run_id = self._db.start_run(tool_id, params, self._log_path)
        self._tool = tool_id

        worker = ToolWorker(log_path=self._log_path)
        worker.fn = make_call(tool_id, values, worker.signals.progress.emit)
        worker.signals.output.connect(self._on_output)
        worker.signals.progress.connect(self._on_progress)
        worker.signals.finished.connect(self._on_finished)
        self._worker = worker

        self._set_busy(True)
        self.started.emit(tool_id)
        self._pool.start(worker)
        return True

    def request_stop(self) -> None:
        if self._worker:
            self._worker.request_stop()

    # ── worker → UI ───────────────────────────────────────────────────────
    def _on_output(self, text: str) -> None:
        self.output.emit(text)

    def _on_progress(self, value: int) -> None:
        self.progress.emit(value)

    def _on_finished(self, ok: bool, status: str, summary: str) -> None:
        if self._run_id is not None:
            self._db.finish_run(self._run_id, status, summary)

        tool = self._tool or ""
        log_path = self._log_path
        self._worker = None
        self._run_id = None
        self._tool = None
        self._set_busy(False)
        self.finished.emit(tool, status, summary, log_path)

    def _set_busy(self, busy: bool) -> None:
        if busy != self._busy:
            self._busy = busy
            self.busyChanged.emit(busy)
