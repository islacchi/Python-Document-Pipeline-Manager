# -*- mode: python ; coding: utf-8 -*-
#
# PyInstaller spec for the desktop app.
#
#   pip install pyinstaller
#   python -m PyInstaller --noconfirm PDFToolkit.spec
#
# Produces dist/PDFToolkit/PDFToolkit.exe (onedir). Inno Setup then wraps
# that folder into a real Windows installer (installer/PDFToolkit.iss).

import os

# The pipeline modules are imported dynamically by the app, so PyInstaller
# cannot discover them on its own.
hiddenimports = [
    "modules.document_manager",
    "modules.brand_reader",
    "modules.batch_printer",
    "modules.config_editor",
]

# Bundle external tools (Tesseract, Poppler, Ghostscript) when vendor/ exists.
datas = []
vendor_dir = os.path.join(SPECPATH, "vendor")
if os.path.isdir(vendor_dir):
    datas.append((vendor_dir, "vendor"))

a = Analysis(
    ["desktop.py"],
    pathex=[SPECPATH],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # The app only uses Qt Widgets; skip the huge WebEngine stack.
    excludes=[
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PDFToolkit",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PDFToolkit",
)
