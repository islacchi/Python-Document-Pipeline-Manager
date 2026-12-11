"""Settings page: a native editor for config_local.json."""

from __future__ import annotations

import os

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import config
from modules import config_editor

_PATH_FILE_KEYS = {"TESSERACT_PATH", "GHOSTSCRIPT_PATH"}
_PATH_DIR_KEYS = {"POPPLER_PATH", "SEARCH_ROOT", "DEST_FOLDER"}


class SettingsPage(QWidget):
    saved = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # key -> (editor widget, type)
        self._fields: dict[str, tuple[QWidget, type]] = {}
        self._wrappers: dict[str, QWidget] = {}
        self._meta: dict[str, str] = {}
        self._tab_keys: list[list[str]] = []
        self._build()

    # ── construction ─────────────────────────────────────────────────────
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(14)

        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Changes are written to config_local.json and applied to the "
            "running app immediately. Built-in defaults live in config.py."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        root.addWidget(self._build_config_banner())

        filter_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter settings…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._apply_filter)
        filter_row.addWidget(self.search, 1)
        root.addLayout(filter_row)

        self.tabs = QTabWidget()
        for category in config_editor.CATEGORIES.values():
            tab = QWidget()
            tab_layout = QVBoxLayout(tab)
            tab_layout.setContentsMargins(0, 0, 0, 0)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            inner = QWidget()
            form = QVBoxLayout(inner)
            form.setContentsMargins(20, 18, 20, 18)
            form.setSpacing(16)

            tab_keys: list[str] = []
            for item in category["items"]:
                display_name, key, converter, validator, help_text = item
                form.addWidget(
                    self._make_field(
                        display_name, key, converter, validator, help_text
                    )
                )
                tab_keys.append(key)
            self._tab_keys.append(tab_keys)
            form.addStretch(1)

            scroll.setWidget(inner)
            tab_layout.addWidget(scroll)

            short_name = (
                category["name"]
                .split("(")[0]
                .replace(" Settings", "")
                .strip()
            )
            self.tabs.addTab(tab, short_name)
        root.addWidget(self.tabs, 1)

        buttons = QHBoxLayout()
        save_btn = QPushButton("Save changes")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._save)
        reload_btn = QPushButton("Reload")
        reload_btn.clicked.connect(self._reload)
        reset_btn = QPushButton("Clear overrides")
        reset_btn.clicked.connect(self._reset)

        self.status = QLabel("")
        self.status.setObjectName("mutedLabel")

        buttons.addWidget(save_btn)
        buttons.addWidget(reload_btn)
        buttons.addWidget(reset_btn)
        buttons.addStretch(1)
        buttons.addWidget(self.status)
        root.addLayout(buttons)

    def _build_config_banner(self) -> QWidget:
        banner = QFrame()
        banner.setObjectName("card")
        layout = QHBoxLayout(banner)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(12)

        text = QVBoxLayout()
        text.setSpacing(2)
        label = QLabel("Settings file")
        label.setObjectName("fieldLabel")
        path_label = QLabel(config.LOCAL_CONFIG_PATH)
        path_label.setObjectName("mutedLabel")
        path_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        path_label.setWordWrap(True)
        text.addWidget(label)
        text.addWidget(path_label)

        open_btn = QPushButton("Open folder")
        open_btn.clicked.connect(self._open_config_folder)

        layout.addLayout(text, 1)
        layout.addWidget(open_btn)
        return banner

    def _make_field(
        self, display_name, key, converter, validator, help_text
    ) -> QWidget:
        wrapper = QWidget()
        box = QVBoxLayout(wrapper)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(4)

        label = QLabel(display_name)
        label.setObjectName("fieldLabel")

        current = getattr(config, key, None)
        editor: QWidget

        if isinstance(current, bool):
            widget = QCheckBox("Enabled")
            widget.setChecked(current)
            editor = widget
            kind = bool
        elif isinstance(current, int):
            widget = QSpinBox()
            widget.setRange(0, 2_147_483_647)
            widget.setValue(int(current))
            editor = widget
            kind = int
        else:
            widget = QLineEdit(str(current or ""))
            if key in _PATH_FILE_KEYS or key in _PATH_DIR_KEYS:
                row = QHBoxLayout()
                row.setContentsMargins(0, 0, 0, 0)
                row.setSpacing(8)
                row.addWidget(widget, 1)
                browse = QPushButton("Browse…")
                browse.clicked.connect(
                    lambda _checked=False, k=key, w=widget: self._browse(k, w)
                )
                row.addWidget(browse)
                holder = QWidget()
                holder.setLayout(row)
                editor = holder
            else:
                editor = widget
            kind = str

        self._fields[key] = (widget, kind)
        self._wrappers[key] = wrapper
        self._meta[key] = f"{display_name} {key} {help_text}".lower()

        help_label = QLabel(help_text)
        help_label.setObjectName("mutedLabel")
        help_label.setWordWrap(True)

        box.addWidget(label)
        box.addWidget(editor)
        box.addWidget(help_label)
        return wrapper

    # ── helpers ─────────────────────────────────────────────────────────
    def _browse(self, key: str, line_edit: QLineEdit) -> None:
        start = line_edit.text().strip() or os.path.expanduser("~")
        if key in _PATH_FILE_KEYS:
            path, _ = QFileDialog.getOpenFileName(
                self, "Choose a file", start, "Executables (*.exe);;All files (*.*)"
            )
        else:
            path = QFileDialog.getExistingDirectory(self, "Choose a folder", start)
        if path:
            line_edit.setText(os.path.normpath(path))

    def _open_config_folder(self) -> None:
        folder = os.path.dirname(config.LOCAL_CONFIG_PATH)
        if not os.path.isdir(folder):
            folder = config.BASE_DIR
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def _apply_filter(self, text: str) -> None:
        query = text.strip().lower()
        for tab_index, keys in enumerate(self._tab_keys):
            any_visible = False
            for key in keys:
                visible = not query or query in self._meta[key]
                self._wrappers[key].setVisible(visible)
                any_visible = any_visible or visible
            self.tabs.setTabVisible(tab_index, any_visible)

    def _value_of(self, key: str):
        widget, kind = self._fields[key]
        if kind is bool:
            return widget.isChecked()
        if kind is int:
            return widget.value()
        return widget.text().strip()

    def _set_status(self, text: str, state: str = "") -> None:
        self.status.setText(text)
        if state == "ok":
            self.status.setStyleSheet("color: #3ddc97;")
        elif state == "warn":
            self.status.setStyleSheet("color: #f5b84b;")
        else:
            self.status.setStyleSheet("")

    def _reload(self) -> None:
        for key, (widget, kind) in self._fields.items():
            value = getattr(config, key, None)
            if kind is bool:
                widget.setChecked(bool(value))
            elif kind is int:
                widget.setValue(int(value or 0))
            else:
                widget.setText(str(value or ""))
        self._set_status("Reloaded from the running configuration.")

    # ── actions ─────────────────────────────────────────────────────────
    def _save(self) -> None:
        overrides = config_editor._load_local_overrides()
        changed: list[tuple[str, object]] = []

        for key in self._fields:
            value = self._value_of(key)
            current = getattr(config, key, None)
            if value == current:
                continue
            if (
                (key in _PATH_FILE_KEYS or key in _PATH_DIR_KEYS)
                and value
                and not os.path.exists(value)
            ):
                answer = QMessageBox.question(
                    self,
                    "Path not found",
                    f"{value}\n\nThis path does not exist on this machine. "
                    "Save it anyway?",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    continue
            overrides[key] = value
            changed.append((key, value))

        if not changed:
            self._set_status("No changes to save.")
            return

        os.makedirs(os.path.dirname(config.LOCAL_CONFIG_PATH), exist_ok=True)
        config_editor._save_local_overrides(overrides)
        for key, value in changed:
            config_editor._sync_session_config(key, value)

        self.saved.emit()
        self._set_status(
            f"Saved {len(changed)} change(s) to config_local.json.", "ok"
        )

    def _reset(self) -> None:
        path = config.LOCAL_CONFIG_PATH
        if not os.path.isfile(path):
            self._set_status("There are no saved overrides.")
            return
        answer = QMessageBox.question(
            self,
            "Clear overrides",
            "Delete config_local.json and return to the built-in defaults?\n\n"
            "Restart the app to fully apply the defaults.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            try:
                os.remove(path)
            except OSError as exc:
                QMessageBox.warning(self, "Could not delete", str(exc))
                return
            self._set_status(
                "Overrides cleared. Restart the app to use the defaults.", "warn"
            )
