"""Background worker that runs a pipeline function off the UI thread.

The modules in ``modules/`` are console programs: they report progress with
``print()``. Instead of rewriting them, the worker redirects stdout/stderr
into Qt signals, so their output streams into the log view while the window
stays responsive.
"""

from __future__ import annotations

import ctypes
import io
import sys
import threading
import traceback

from PySide6.QtCore import QObject, QRunnable, Signal


class WorkerSignals(QObject):
    output = Signal(str)
    progress = Signal(int)
    finished = Signal(bool, str, str)  # ok, status ("success"/"failed"/"stopped"), summary


class _SignalWriter(io.TextIOBase):
    """File-like object that forwards everything written to it as a signal."""

    encoding = "utf-8"
    errors = "replace"

    def __init__(self, emit) -> None:
        self._emit = emit

    def write(self, text: str) -> int:
        if text:
            self._emit(text)
        return len(text)

    def flush(self) -> None:  # nothing buffered
        pass

    def isatty(self) -> bool:
        return False


class ToolWorker(QRunnable):
    """Runs one callable in a thread-pool thread and streams its output."""

    def __init__(self, log_path: str = "") -> None:
        super().__init__()
        self.signals = WorkerSignals()
        self.fn = None
        self.log_path = log_path
        self._log = open(log_path, "a", encoding="utf-8") if log_path else None
        self._thread_ident: int | None = None

    # ── execution ─────────────────────────────────────────────────────────
    def run(self) -> None:
        self._thread_ident = threading.get_ident()
        writer = _SignalWriter(self._emit)
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = writer, writer
        try:
            result = self.fn()
            summary = ""
            if isinstance(result, dict):
                summary = str(result.get("summary", ""))
            self.signals.finished.emit(True, "success", summary)
        except KeyboardInterrupt:
            self.signals.finished.emit(False, "stopped", "Stopped by user.")
        except BaseException as exc:  # noqa: BLE001 - SystemExit from missing deps too
            traceback.print_exc()
            self.signals.finished.emit(
                False, "failed", f"{type(exc).__name__}: {exc}"
            )
        finally:
            sys.stdout, sys.stderr = old_out, old_err
            if self._log:
                self._log.close()

    def _emit(self, text: str) -> None:
        if self._log:
            self._log.write(text)
            self._log.flush()
        self.signals.output.emit(text)

    # ── best-effort cancellation ─────────────────────────────────────────
    def request_stop(self) -> None:
        """Raise KeyboardInterrupt inside the worker thread.

        CPython checks for the pending exception between bytecodes, so it is
        delivered at a safe point. Long C calls (printing, OCR) finish first.
        """
        ident = self._thread_ident
        if not ident:
            return
        result = ctypes.pythonapi.PyThreadState_SetAsyncExc(
            ctypes.c_ulong(ident), ctypes.py_object(KeyboardInterrupt)
        )
        if result > 1:  # something went wrong – undo it
            ctypes.pythonapi.PyThreadState_SetAsyncExc(
                ctypes.c_ulong(ident), ctypes.c_void_p(0)
            )
