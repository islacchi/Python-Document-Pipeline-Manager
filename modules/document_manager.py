import hashlib
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures import TimeoutError as FuturesTimeout
from datetime import datetime

# Dynamic path config resolution
try:
    import config
except ImportError:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import config

missing = []
try:
    import pdfplumber  # type: ignore[import-not-found]
    from pypdf import PdfReader
except ImportError:
    missing.append("pypdf pdfplumber")

if missing:
    print(f"Missing dependencies. Run: pip install {' '.join(missing)}")
    sys.exit(1)

# ============================================================
#  CONFIGURATION
# ============================================================
SEARCH_ROOT     = config.SEARCH_ROOT
DEST_FOLDER     = config.DEST_FOLDER
LOG_FILE        = config.SCAN_LOG_FILE
MAX_WORKERS     = config.MAX_WORKERS
MAX_PAGES       = config.MAX_PAGES
TEXT_THRESHOLD  = config.TEXT_THRESHOLD
FILE_TIMEOUT    = config.FILE_TIMEOUT
MIN_FILE_SIZE   = config.MIN_FILE_SIZE
MAX_FILE_SIZE   = config.MAX_FILE_SIZE
MOVE_FILES      = config.MOVE_FILES
SKIP_HIDDEN     = config.SKIP_HIDDEN
SKIP_DUPLICATES = config.SKIP_DUPLICATES
TESSERACT_PATH  = config.TESSERACT_PATH
POPPLER_PATH    = config.POPPLER_PATH
OCR_DPI         = config.OCR_DPI
# ============================================================

try:
    import pytesseract  # type: ignore[import-not-found]
    from pdf2image import convert_from_path  # type: ignore[import-not-found]
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# ── Identifiers ──────────────────────────────────────────────────────────────
# A PDF qualifies only when BOTH conditions are true:
#   1. At least ONE keyword in KEYWORDS is found in the text (case-insensitive)
#   2. At least MATCH_THRESHOLD of the MATCHERS regex patterns also match
KEYWORDS = config.MATCH_KEYWORDS

MATCHERS = [re.compile(p, re.IGNORECASE) for p in config.MATCH_PATTERNS]

# How many regex patterns must match (in addition to all keywords)
MATCH_THRESHOLD = config.MATCH_THRESHOLD


# ── Per-page early exit ──────────────────────────────────────────────────────
# AND logic: a PDF qualifies only when every keyword is found AND at least
# MATCH_THRESHOLD regex patterns match.
# Pages are consumed one at a time; exits as soon as both conditions are met.

def _match_pages(page_texts) -> tuple[bool, int, int]:
    """
    Consume page_texts (iterator) one page at a time.
    Accumulates keyword hits and regex hits across pages.
    Returns (matched, regex_hit_count, total_chars) the moment both
    conditions are satisfied (any one keyword found AND regex threshold
    met), or after all pages if either condition is never met.
    """
    keywords_lower = [k.lower() for k in KEYWORDS]
    keywords_found: set[int] = set()
    patterns_found: set[int] = set()
    total_chars = 0

    for text in page_texts:
        if not text:
            continue
        total_chars += len(text)
        text_lower = text.lower()

        for i, kw in enumerate(keywords_lower):
            if i not in keywords_found and kw in text_lower:
                keywords_found.add(i)

        for i, pattern in enumerate(MATCHERS):
            if i not in patterns_found and pattern.search(text):
                patterns_found.add(i)

        any_keyword_met = len(keywords_found) >= 1   # OR — any one keyword qualifies
        threshold_met   = len(patterns_found) >= MATCH_THRESHOLD

        if any_keyword_met and threshold_met:
            return True, len(patterns_found), total_chars

    return False, len(patterns_found), total_chars


def _pypdf_page_texts(pdf_path: str):
    """Yield page text strings from pypdf, up to MAX_PAGES."""
    reader = PdfReader(pdf_path)
    for page in reader.pages[:MAX_PAGES]:
        yield page.extract_text() or ""


def _pdfplumber_page_texts(pdf_path: str):
    """Yield page text strings from pdfplumber, up to MAX_PAGES."""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages[:MAX_PAGES]:
            yield page.extract_text() or ""


def _ocr_page_texts(pdf_path: str):
    """Yield OCR'd text per page. Only called as last resort."""
    images = convert_from_path(
        pdf_path, first_page=1, last_page=MAX_PAGES,
        poppler_path=POPPLER_PATH, dpi=OCR_DPI,
    )
    for img in images:
        yield pytesseract.image_to_string(img, config="--psm 6")


# ── Main match function ──────────────────────────────────────────────────────

def is_match(pdf_path: str) -> tuple[bool, int, str | None]:
    """
    Returns (matched, match_count, error).
    Tries pypdf first page-by-page with early exit,
    falls back to pdfplumber if text yield is too low,
    falls back to OCR only if text is still below threshold.
    """
    try:
        # ── Pass 1: pypdf (fastest) ──────────────────────────
        matched, count, chars = _match_pages(_pypdf_page_texts(pdf_path))
        if matched:
            return True, count, None
        if chars >= TEXT_THRESHOLD:
            # Has text but didn't match — no point trying pdfplumber or OCR
            return False, count, None

        # ── Pass 2: pdfplumber (better layout handling) ──────
        matched, count, chars = _match_pages(_pdfplumber_page_texts(pdf_path))
        if matched:
            return True, count, None
        if chars >= TEXT_THRESHOLD:
            return False, count, None

        # ── Pass 3: OCR (last resort — image-based PDFs) ─────
        if OCR_AVAILABLE:
            matched, count, _ = _match_pages(_ocr_page_texts(pdf_path))
            return matched, count, None

        return False, 0, None

    except Exception as e:  # noqa: BLE001 — deliberate: malformed PDFs from
        # pypdf/pdfplumber/pytesseract can raise unpredictable internal
        # exception types; one bad file must not crash the whole scan.
        return False, 0, str(e)


# ── File size pre-filter ─────────────────────────────────────────────────────
# Eliminates obviously useless files before any PDF parsing begins.

def size_ok(pdf_path: str) -> bool:
    try:
        size = os.path.getsize(pdf_path)
        return size >= MIN_FILE_SIZE and not (MAX_FILE_SIZE and size > MAX_FILE_SIZE)
    except OSError:
        return False


# ── Content hash ─────────────────────────────────────────────────────────────
# SHA-256 of the first 512 KB is fast and collision-proof for practical use.
# Full-file hash is used for small files; partial for large ones to keep speed.

HASH_SAMPLE_BYTES = 512 * 1024  # 512 KB

def file_hash(pdf_path: str) -> str | None:
    try:
        h = hashlib.sha256()
        size = os.path.getsize(pdf_path)
        with open(pdf_path, "rb") as f:
            if size <= HASH_SAMPLE_BYTES:
                h.update(f.read())
            else:
                # Hash first + last chunk to catch both header and content diffs
                h.update(f.read(HASH_SAMPLE_BYTES // 2))
                f.seek(-(HASH_SAMPLE_BYTES // 2), 2)
                h.update(f.read())
        return h.hexdigest()
    except OSError:
        return None
    
# ── Checkpoint (resumability) ────────────────────────────────

def _load_checkpoint(path: str) -> set[str]:
    if not os.path.isfile(path):
        return set()
    try:
        with open(path, "r", encoding="utf-8") as f:
            return {line.strip() for line in f if line.strip()}
    except OSError:
        return set()

def _mark_done(fh, pdf_path: str) -> None:
    fh.write(os.path.realpath(pdf_path) + "\n")
    fh.flush()
    os.fsync(fh.fileno())


# ── Drive walk ───────────────────────────────────────────────────────────────

HIDDEN_PREFIXES = (".", "$", "~")
SKIP_DIRS = {"system volume information", "windows", "winnt", "program files",
             "program files (x86)", "programdata"}


def _is_within(path: str, folder: str) -> bool:
    """True when *path* is inside *folder* (proper path check, not a prefix)."""
    try:
        path_n = os.path.normcase(os.path.realpath(path))
        folder_n = os.path.normcase(os.path.realpath(folder))
        return os.path.commonpath([path_n, folder_n]) == folder_n
    except ValueError:  # different drives
        return False

def walk_pdfs(root: str, exclude: str = ""):
    # Resolve both paths so comparison is reliable regardless of trailing
    # slashes, relative paths, or mixed case (important on Windows).
    abs_root    = os.path.realpath(root)
    abs_exclude = os.path.realpath(exclude) if exclude else None

    for dirpath, dirnames, filenames in os.walk(abs_root):
        print(f"  Scanning: {dirpath}", end="\r", flush=True)
        abs_dirpath = os.path.realpath(dirpath)

        # Prune destination folder so os.walk never descends into it.
        # Prevents re-reading already-copied files when dest is inside root.
        if abs_exclude:
            dirnames[:] = [
                d for d in dirnames
                if os.path.realpath(os.path.join(abs_dirpath, d)) != abs_exclude
            ]

        if SKIP_HIDDEN:
            dirnames[:] = [
                d for d in dirnames
                if not d.startswith(HIDDEN_PREFIXES)
                and d.lower() not in SKIP_DIRS
            ]

        for name in filenames:
            if name.lower().endswith(".pdf"):
                full = os.path.join(dirpath, name)
                # Also skip any PDF sitting inside the destination folder
                # (commonpath, so C:\out never excludes C:\output).
                if abs_exclude and _is_within(full, abs_exclude):
                    continue
                if size_ok(full):
                    yield full


# ── Move / copy ──────────────────────────────────────────────────────────────

def safe_destination(dest_folder: str, filename: str) -> str:
    dest = os.path.join(dest_folder, filename)
    if not os.path.exists(dest):
        return dest
    base, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(dest):
        dest = os.path.join(dest_folder, f"{base}({counter}){ext}")
        counter += 1
    return dest

def transfer_file(src: str, dest_folder: str) -> str:
    dest = safe_destination(dest_folder, os.path.basename(src))
    if MOVE_FILES:
        shutil.move(src, dest)
    else:
        shutil.copy2(src, dest)
    return dest


# ── Worker (runs in subprocess — avoids GIL for CPU-bound extraction) ────────

def process_file(args: tuple) -> dict:
    """Top-level function required for ProcessPoolExecutor pickling."""
    pdf_path, dest_folder, dry_run = args
    matched, count, error = is_match(pdf_path)
    result = {
        "path":    pdf_path,
        "matched": matched,
        "count":   count,
        "dest":    None,
        "error":   error,
    }
    if matched and not error and not dry_run:
        try:
            result["dest"] = transfer_file(pdf_path, dest_folder)
        except Exception as e:  # noqa: BLE001
            result["error"] = f"Transfer failed: {e}"
            result["matched"] = False
    return result


# ── Main ─────────────────────────────────────────────────────────────────────

def run(
    search_root: str,
    dest_folder: str,
    dry_run: bool = False,
    progress_callback=None,
) -> dict:
    """Scan *search_root* and copy/move matching PDFs to *dest_folder*.

    dry_run=True only reports matches - nothing is copied or moved.
    progress_callback, when given, is called after each processed file with
    (processed, total, matched, skipped, errors, duplicates).
    Returns a summary dict (also usable by the desktop app).
    """
    os.makedirs(dest_folder, exist_ok=True)
    log_path = os.path.join(dest_folder, LOG_FILE)
    checkpoint_path = os.path.join(dest_folder, config.CHECKPOINT_FILE)
    already_done = set() if dry_run else _load_checkpoint(checkpoint_path)

    print(f"Scanning   : {search_root}")
    print(f"Destination: {dest_folder}")
    print(f"Mode       : {'MOVE' if MOVE_FILES else 'COPY'}")
    print(f"Workers    : {MAX_WORKERS} (process pool)")
    print(f"Keywords   : {KEYWORDS}")
    print(f"Threshold  : {MATCH_THRESHOLD} of {len(MATCHERS)} regex patterns")
    print(f"OCR        : {'enabled' if OCR_AVAILABLE else 'disabled (install pytesseract + pdf2image)'}\n")
    if already_done:
        print(f"Resuming   : {len(already_done)} file(s) already processed — skipping them")
    print()

    seen_hashes: set[str] = set()  # tracks content hashes to skip true duplicates
    print("Walking file system and processing concurrently...\n")
    all_pdfs  = walk_pdfs(search_root, exclude=dest_folder)  # generator — no list()
    total     = 0  # incremented as files are discovered

    matched_files = []
    skipped_files = []
    error_files   = []
    processed     = 0

    # ProcessPoolExecutor: each worker is a separate Python process.
    # Bypasses the GIL — CPU-bound PDF parsing and OCR run truly in parallel.
    duplicate_files = []

    checkpoint_fh = None if dry_run else open(checkpoint_path, "a", encoding="utf-8")  # noqa: SIM115
    try:

        with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures: dict = {}

            # Stream paths from the walker directly into the pool as they are
            # discovered — walk and process run concurrently instead of
            # waiting for the full walk to finish before any work begins.
            for pdf_path in all_pdfs:

                # Resume support: skip files a prior (interrupted) run already
                # finished, before spending time on hashing or dispatch.
                if os.path.realpath(pdf_path) in already_done:
                    continue

                # Duplicate check in main process (can't share sets across workers)
                if SKIP_DUPLICATES:
                    h = file_hash(pdf_path)
                    if h is not None and h in seen_hashes:
                        duplicate_files.append(pdf_path)
                        continue
                    if h:
                        seen_hashes.add(h)

                total += 1
                future = executor.submit(process_file, (pdf_path, dest_folder, dry_run))
                futures[future] = pdf_path

            def _report() -> None:
                if progress_callback:
                    progress_callback(
                        processed,
                        total,
                        len(matched_files),
                        len(skipped_files),
                        len(error_files),
                        len(duplicate_files),
                    )

            # Drain completed futures
            for future in as_completed(futures):
                processed += 1
                try:
                    r = future.result(timeout=FILE_TIMEOUT)
                except FuturesTimeout:
                    path = futures[future]
                    error_files.append((path, "Timed out"))
                    print(f"  [TIMEOUT] ({processed}/{total})  {os.path.basename(path)}")
                    _report()
                    continue
                except Exception as e:  # noqa: BLE001
                    path = futures[future]
                    error_files.append((path, str(e)))
                    print(f"  [ERROR]   ({processed}/{total})  {os.path.basename(path)}  → {e}")
                    _report()
                    continue

                # Only files whose result came back are marked done, so an
                # interrupted run resumes exactly where it stopped.
                if checkpoint_fh is not None:
                    _mark_done(checkpoint_fh, r["path"])

                bar = f"({processed}/{total})"
                if r["error"] and not r["matched"]:
                    error_files.append((r["path"], r["error"]))
                    print(f"  [ERROR]   {bar}  {os.path.basename(r['path'])}  → {r['error']}")
                elif r["matched"]:
                    matched_files.append((r["path"], r["dest"]))
                    if dry_run:
                        action = "MATCH"
                    else:
                        action = "MOVED" if MOVE_FILES else "COPIED"
                    print(f"  [{action}]  {bar}  {os.path.basename(r['path'])}  [hits: {r['count']}]")
                else:
                    skipped_files.append(r["path"])
                    if processed % 50 == 0:
                        print(f"  [skip]    {bar}  (last: {os.path.basename(r['path'])})")
                _report()

            if duplicate_files:
                print(f"\nSkipped {len(duplicate_files)} duplicate(s) (same content, different path).")

    except (KeyboardInterrupt, Exception):
        if checkpoint_fh is not None:
            checkpoint_fh.close()
        print("\nInterrupted — re-run the same search/destination to resume.")
        raise
    else:
        if checkpoint_fh is not None:
            checkpoint_fh.close()
        if not dry_run:
            try:
                os.remove(checkpoint_path)   # clean finish — resume no longer needed
            except OSError:
                pass

    # ── Write log ────────────────────────────────────────────
    with open(log_path, "w", encoding="utf-8") as log:
        mode = "MOVE" if MOVE_FILES else "COPY"
        log.write(
            f"PDF Scan & {mode} Report"
            f"{' (DRY RUN)' if dry_run else ''}\n"
        )
        log.write(f"Run at    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")  # noqa: DTZ005
        log.write(f"Root      : {os.path.abspath(search_root)}\n")
        log.write(f"Dest      : {os.path.abspath(dest_folder)}\n")
        log.write(f"Mode      : {mode}\n")
        log.write(f"OCR       : {'enabled' if OCR_AVAILABLE else 'disabled'}\n")
        log.write(f"Workers   : {MAX_WORKERS}\n")
        log.write("=" * 70 + "\n\n")

        section = "MATCHED (dry run)" if dry_run else "MATCHED & TRANSFERRED"
        log.write(f"{section} ({len(matched_files)})\n")
        log.write("-" * 70 + "\n")
        log.writelines(
            f"  SRC: {src}\n  DST: {dst or '(dry run - not copied)'}\n\n"
            for src, dst in matched_files
        )

        log.write(f"\nSKIPPED — no match ({len(skipped_files)})\n")
        log.write("-" * 70 + "\n")
        log.writelines(f"  {path}\n" for path in skipped_files)

        log.write(f"\nDUPLICATES SKIPPED ({len(duplicate_files)})\n")
        log.write("-" * 70 + "\n")
        log.writelines(f"  {path}\n" for path in duplicate_files)

        log.write(f"\nERRORS ({len(error_files)})\n")
        log.write("-" * 70 + "\n")
        log.writelines(f"  {path}\n  → {err}\n\n" for path, err in error_files)

        log.write("\n" + "=" * 70 + "\n")
        log.write(f"Total scanned : {total}\n")
        log.write(f"Matched       : {len(matched_files)}\n")
        if not dry_run:
            log.write(f"Transferred   : {len(matched_files)}\n")
        log.write(f"Skipped       : {len(skipped_files)}\n")
        log.write(f"Duplicates    : {len(duplicate_files)}\n")
        log.write(f"Errors        : {len(error_files)}\n")

    print(f"\n{'='*50}")
    if dry_run:
        print("DRY RUN — nothing was copied or moved.")
    print(f"Scanned    : {total}")
    print(f"Matched    : {len(matched_files)}")
    if not dry_run:
        print(f"Transferred: {len(matched_files)}")
    print(f"Skipped    : {len(skipped_files)}")
    print(f"Duplicates : {len(duplicate_files)}")
    print(f"Errors     : {len(error_files)}")
    print(f"Log        : {log_path}")

    return {
        "scanned": total,
        "matched": len(matched_files),
        "skipped": len(skipped_files),
        "duplicates": len(duplicate_files),
        "errors": len(error_files),
        "log_path": log_path,
        "summary": (
            f"{len(matched_files)} matched"
            + (" (dry run)" if dry_run else "")
            + f" · {len(skipped_files)} skipped · {len(error_files)} errors"
        ),
    }


if __name__ == "__main__":
    # Required guard for ProcessPoolExecutor on Windows
    root = SEARCH_ROOT.strip()
    if not root:
        root = input("Enter the drive or folder to scan (e.g. C:\\ or D:\\docs): ").strip().strip('"')

    dest = DEST_FOLDER.strip()
    if not dest:
        dest = input("Enter the destination folder for matched PDFs: ").strip().strip('"')

    if not os.path.exists(root):
        print(f"Error: '{root}' does not exist.")
        sys.exit(1)

    run(root, dest)