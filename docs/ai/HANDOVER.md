# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-09. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 (PR #69, #71, #73: scanned, not_english, retry) and F2 (PR #75: Docling tables). Log PRs #70, #72, #74, #76.
- F2 how: `ingestion.parser="docling"` in `src/ingestion/docling_parser.py`. pdfplumber keeps text and pages; Docling gives tables and captions. If Docling fails, pdfplumber tables are used. DD-096.
- F2 tests: `tests/test_docling_parser.py` (8). `docling` is left out of the shared parser list in `tests/conftest.py` because it is slow.
- F2 not done: Docling models are not pinned or prefetched offline (they download from Hugging Face on first use).
- Docling is installed in the venv. Docker Desktop must be running for the full suite (about 13 min).
- Next step: F4 (`feat/qwen3-vl`, Qwen3-VL-4B for all). Check `docs/ai/DEPENDENCIES.md` first. Start a fresh session.
- Commands: `python -m pytest -o addopts= -q tests/test_docling_parser.py`, `python -m src.cli validate-benchmark`.
