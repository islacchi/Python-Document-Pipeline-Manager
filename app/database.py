"""SQLite-backed memory for the desktop app.

Two small tables keep the app's state between launches:

* ``runs``        – one row per pipeline run (tool, inputs, status, log path)
* ``preferences`` – last-used folders and other small UI values

The database lives in the per-user data folder, so it survives upgrades.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time

import config  # project root is on sys.path

APP_NAME = "PDFToolkit"


def data_dir() -> str:
    """Return the writable per-user folder used for the database and logs."""
    path = config.USER_DATA_DIR
    os.makedirs(path, exist_ok=True)
    return path


def logs_dir() -> str:
    path = os.path.join(data_dir(), "logs")
    os.makedirs(path, exist_ok=True)
    return path


DB_PATH = os.path.join(data_dir(), "history.db")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tool        TEXT NOT NULL,
    params      TEXT NOT NULL DEFAULT '{}',
    status      TEXT NOT NULL DEFAULT 'running',
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    summary     TEXT NOT NULL DEFAULT '',
    log_path    TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS preferences (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def _timestamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


class HistoryDB:
    """Thin wrapper around the SQLite file (used from the UI thread only)."""

    def __init__(self, path: str = DB_PATH) -> None:
        self.path = path
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    # ── runs ──────────────────────────────────────────────────────────────
    def start_run(self, tool: str, params: dict, log_path: str) -> int:
        cursor = self._conn.execute(
            "INSERT INTO runs (tool, params, status, started_at, log_path) "
            "VALUES (?, ?, 'running', ?, ?)",
            (tool, json.dumps(params, ensure_ascii=False), _timestamp(), log_path),
        )
        self._conn.commit()
        return int(cursor.lastrowid)

    def finish_run(self, run_id: int, status: str, summary: str = "") -> None:
        self._conn.execute(
            "UPDATE runs SET status = ?, finished_at = ?, summary = ? WHERE id = ?",
            (status, _timestamp(), summary, run_id),
        )
        self._conn.commit()

    def list_runs(self, limit: int = 200) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [dict(row) for row in rows]

    def clear_runs(self) -> None:
        self._conn.execute("DELETE FROM runs")
        self._conn.commit()

    # ── preferences ───────────────────────────────────────────────────────
    def get_pref(self, key: str, default: str = "") -> str:
        row = self._conn.execute(
            "SELECT value FROM preferences WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def set_pref(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO preferences (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()
