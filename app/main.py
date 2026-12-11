"""Application bootstrap: QApplication, theme, database, main window."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.database import HistoryDB
from app.main_window import MainWindow
from app.theme import apply_theme


def main(argv: list[str] | None = None) -> int:
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("PDF Processing Toolkit")
    app.setApplicationDisplayName("PDF Processing Toolkit")
    app.setOrganizationName("PDFToolkit")
    apply_theme(app)

    db = HistoryDB()
    window = MainWindow(db)
    window.show()

    code = app.exec()
    db.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
