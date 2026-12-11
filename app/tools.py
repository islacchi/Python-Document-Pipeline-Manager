"""Tool catalogue: what each page runs and which inputs it needs."""

from __future__ import annotations

import importlib
from dataclasses import dataclass


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    kind: str = "dir"  # "dir" | "file"
    config_key: str = ""  # pre-fill from config when set
    placeholder: str = ""
    required: bool = True


@dataclass(frozen=True)
class ToolSpec:
    id: str
    title: str
    short: str
    description: str
    fields: tuple[FieldSpec, ...]
    action: str
    module: str
    progress_mode: str = "busy"  # "busy" | "percent"


TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec(
        id="scanner",
        title="Scan PDFs",
        short="Scan & copy",
        description=(
            "Walk a drive or folder, read every PDF, and copy the ones that "
            "match the certificate keywords and patterns into a destination folder."
        ),
        fields=(
            FieldSpec(
                "search_root",
                "Drive or folder to scan",
                "dir",
                "SEARCH_ROOT",
                r"e.g. C:\ or D:\certificates",
            ),
            FieldSpec(
                "dest_folder",
                "Destination for matched PDFs",
                "dir",
                "DEST_FOLDER",
                r"e.g. D:\matched",
            ),
        ),
        action="Start scan",
        module="modules.document_manager",
        progress_mode="percent",
    ),
    ToolSpec(
        id="brand",
        title="Brand Reader",
        short="Brand reader",
        description=(
            "Extract brand name, registration number, validity and manufacturer "
            "fields from every PDF in a folder into a formatted Excel report. "
            "Unchanged files are served from the cache on re-runs."
        ),
        fields=(
            FieldSpec(
                "folder",
                "Folder containing PDFs",
                "dir",
                "",
                r"e.g. D:\certificates",
            ),
        ),
        action="Extract to Excel",
        module="modules.brand_reader",
        progress_mode="percent",
    ),
    ToolSpec(
        id="printer",
        title="Batch Print",
        short="Batch print",
        description=(
            "Send the configured page range of every PDF in a folder to the "
            "Windows printer queue in natural order, with live spooler status."
        ),
        fields=(
            FieldSpec(
                "folder",
                "Folder containing PDFs",
                "dir",
                "",
                r"e.g. D:\certificates",
            ),
        ),
        action="Start printing",
        module="modules.batch_printer",
        progress_mode="percent",
    ),
)

TOOL_BY_ID = {tool.id: tool for tool in TOOLS}


# ── module availability ──────────────────────────────────────────────────────
_probe_cache: dict[str, str | None] = {}


def probe_module(module_name: str) -> str | None:
    """Import *module_name*, returning an error message when it can't load.

    The pipeline modules call ``sys.exit(1)`` when a dependency is missing,
    so ``SystemExit`` is treated like any other import failure.
    """
    if module_name not in _probe_cache:
        try:
            importlib.import_module(module_name)
            _probe_cache[module_name] = None
        except (SystemExit, Exception) as exc:  # noqa: BLE001
            message = str(exc).strip()
            _probe_cache[module_name] = message or "missing dependencies"
    return _probe_cache[module_name]


# ── call construction ───────────────────────────────────────────────────────
def make_call(tool_id: str, values: dict[str, str], emit_progress):
    """Return a zero-argument callable that runs the selected tool."""
    if tool_id == "scanner":
        from modules import document_manager

        dry_run = values.get("dry_run") == "1"

        def report(processed, total, matched, skipped, errors, duplicates):
            emit_progress(int(100 * processed / total) if total else 0)

        return lambda: document_manager.run(
            values["search_root"],
            values["dest_folder"],
            dry_run=dry_run,
            progress_callback=report,
        )

    if tool_id == "brand":
        from modules import brand_reader

        def report(processed, total):
            emit_progress(int(100 * processed / total) if total else 0)

        return lambda: brand_reader.run(
            values["folder"], progress_callback=report
        )

    if tool_id == "printer":
        return _make_print_call(values["folder"], emit_progress)

    raise ValueError(f"Unknown tool: {tool_id}")


def _make_print_call(folder: str, emit_progress):
    """Wrap batch printing so its ASCII dashboard drives a real progress bar."""
    from modules import batch_printer as bp

    original_render = bp.render_dashboard
    original_clear = bp.clear_screen
    last = {"processed": -1}

    def render(pdfs: list, statuses: dict, jobs: list) -> None:
        total = len(pdfs)
        done = sum(1 for s in statuses.values() if s == bp.STATUS_DONE)
        failed = sum(1 for s in statuses.values() if s == bp.STATUS_FAILED)
        processed = done + failed
        emit_progress(int(100 * processed / total) if total else 0)
        if processed != last["processed"]:
            last["processed"] = processed
            print(
                f"  [{processed}/{total}] sent={done} "
                f"failed={failed} in spooler={len(jobs)}"
            )

    def call():
        # The console dashboard and `cls` don't make sense inside a GUI.
        bp.clear_screen = lambda: None
        bp.render_dashboard = render
        try:
            return bp.run(folder)
        finally:
            bp.render_dashboard = original_render
            bp.clear_screen = original_clear

    return call
