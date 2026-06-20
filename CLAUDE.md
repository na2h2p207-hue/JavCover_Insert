# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A desktop tool that renames JAV video files by scraping the correct Japanese
title from JavTrailers (and FC2 for FC2 content), then downloads the cover,
crops it to a 378:538 portrait ratio, and embeds it into the MP4 as cover art.
It also repairs/standardizes MP4 structure (faststart) along the way.

There are two ways to drive the same logic:
- **GUI** (`JavCover_WebView.py`) — the shipped app.
- **CLI** (`rename/*.py`) — the same core functions, scriptable.

## Commands

This project has no build/test/lint tooling — it is a Python script app run
directly. There is no test suite.

```bash
# Install deps (only needed when running from source)
pip install pywebview pythonnet cloudscraper mutagen Pillow requests

# Run the GUI
python JavCover_WebView.py

# CLI: batch process a directory (dry run = no changes)
python rename/rename_movies.py --dir "/path/to/videos" --dry-run
python rename/rename_movies.py --dir "/path/to/videos"            # live
python rename/rename_movies.py --dir "/path" --target "file.mp4"  # one file
python rename/rename_movies.py --dir "/path" --yes                # skip live warning

# CLI: manual single-file fix (re-embed an existing cover + faststart)
python rename/manual_fix.py "/path/video.mp4"

# CLI: just faststart a file (or all MP4s in the parent dir if no arg)
python rename/faststart.py "/path/video.mp4"
```

`ffmpeg` must be on PATH for faststart and repair to work; cover embedding
needs `mutagen`, cropping needs `Pillow` — each is guarded and degrades
gracefully if missing.

The Windows `.bat` files (`_drag_to_rename.bat`, `_drag_to_manual.bat`) are
drag-and-drop wrappers around the CLI scripts.

## Architecture

### Core pipeline — `rename/rename_movies.py`
`process_directory()` is the single entry point used by both GUI and CLI. For
each `.mp4` it: extracts the code from the filename → checks/repairs MP4
structure → fetches metadata → builds the new name → renames → downloads,
crops, saves, and embeds the cover. Key pieces:

- **Code extraction** is filename-regex driven and handles several formats
  (standard `ABW-009`, zero-padded `iptd00764`→`IPTD-764`, 4-digit `DV-1234`,
  FC2). See the README's "番号格式" table for the supported cases.
- **Suffix preservation** — version tags like `无码-lada`, `-C`, `-UC` are
  detected from the original filename and re-appended so they survive renaming.
- **Metadata scraping** — JavTrailers via `cloudscraper` (Cloudflare bypass);
  title is pulled from `og:description`/`twitter:description`/`meta`/`h1` in
  priority order, then run through `remove_duplicates()` to strip JavTrailers'
  trailing romaji and duplicated name suffixes. FC2 is a separate path.
- **MP4 repair / faststart** — `check_file_structure()` detects the corrupt
  `dat` atom left by LosslessCut; `repair_with_ffmpeg()` and
  `apply_faststart()` use ffmpeg `-c copy -movflags +faststart` to move the
  `moov` atom to the front (targeting offset 28).
- **Cover handling** — `process_and_save_cover()` crops landscape covers to
  keep the right side at ratio 378/800, saves to the cover dir, and returns
  bytes for `embed_cover()` (mutagen `covr` atom, with re-read verification).

### FC2 path — `rename/fc2_scraper.py`
`get_fc2_metadata(fc2_id)` scrapes `adult.contents.fc2.com` directly with
`requests` (sets `age_check_done=1` cookie to bypass age gating). Returns
`(title, cover_url)`.

### Manual fix — `rename/manual_fix.py`
For files the main pipeline can't handle. Does NOT scrape — it extracts the
code, looks up an already-downloaded cover in the cover dir, runs faststart
(which strips existing cover art), then re-embeds. Has its own
`apply_faststart`/`embed_cover` independent of `rename_movies.py`.

### GUI ↔ core bridge — `JavCover_WebView.py` + `gui/`
PyWebView frameless window loading `gui/index.html`. The `Api` class is exposed
to JS as `pywebview.api`; HTML buttons call `start_javcover()` / `start_manual()`
which open a file dialog and run the core functions on a daemon thread.

Communication back to the UI is unusual and important to understand:
- `BridgeLogger` replaces `sys.stdout`/`sys.stderr`. Every `print()` in the
  core scripts is forwarded to the JS log area via `evaluate_js`.
- A `print("[COVER_PATH] ...")` line is a **control message**, not a log line —
  `BridgeLogger.write()` intercepts it and pushes the cover into the preview.
  Preserve this convention if you touch cover-saving code.
- Progress flows through `progress_callback(idx, pct, msg)` passed into
  `process_directory`, marshalled to `window.update_progress(...)` in JS.

The `gui/` front end (`index.html`, `style.css`, `script.js`) is plain
HTML/CSS/JS with no framework or build step. JS exposes `window.*` functions
(`update_progress`, `append_log`, `set_cover`, `set_path_input`, `reset_ui`)
that Python calls; Python exposes `Api` methods that JS calls.

### Cover directory convention
Default cover output dir is `<project_parent>/cover` (sibling of the repo).
The GUI lets the user override it; `manual_fix.py` reads from the same default
location to find covers to re-embed. The `cover/` and `images/` dirs are
git-ignored.

## Packaging
PyInstaller, bundling `gui/` and `rename/` as added data. macOS builds run via
GitHub Actions (`.github/workflows/build-macos.yml`, manual `workflow_dispatch`)
producing a `.dmg`. The Windows spec lives in
`archive/build_artifacts/JavCover.spec` (paths there resolve relative to the
spec via `SPECPATH`). Frozen-vs-source paths are handled in code with
`sys._MEIPASS` / `sys.frozen` checks.

## Notes for editing
- Path handling targets both Windows and macOS; keep `os.sep`→`/` conversions
  when passing paths into `evaluate_js`.
- The core scripts print a lot of Chinese/UTF-8 text and call
  `sys.stdout.reconfigure(encoding='utf-8')` defensively — keep that intact.
- Title parsing in `rename_movies.py` has two near-duplicate extraction blocks
  (`_extract_metadata_from_page` and the inline block in
  `get_metadata_via_jt_cloudscraper`); changes to title cleaning usually need to
  touch both.
