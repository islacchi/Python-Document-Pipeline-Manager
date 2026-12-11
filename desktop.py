"""Desktop entry point for the PDF Processing Toolkit.

Run from source with:

    python desktop.py

The ``freeze_support()`` call is required on Windows because the scanner and
brand reader use process pools; PyInstaller-packaged builds rely on it too.
"""

import multiprocessing

from app.main import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
