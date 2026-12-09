# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-09. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: PR #69 (F1 task 1, scanned PDFs rejected, DD-095..DD-100), PR #70 (log).
- F1 task 2 on branch `feat/not-english` (not pushed): English-only check, error code `not_english`, DD-101.
- How: `src/ingestion/language.py` counts "the"/"ing"/"and" per letter; below 0.01 on 500+ letters is refused (`parser_base.py`). A word-list check failed on `doc4.pdf` (no spaces), so DD-101 differs from the plan.
- New fields in `IngestionConfig`: `min_english_rate`, `min_letters_for_language_check`. Run fingerprints change.
- Tests: `tests/test_language.py`, `tests/test_scanned_gate.py`. `pgvector` is missing in this venv, so `tests/test_postgres_library.py` does not load.
- Next step: Manish approves push and PR. After merge: DIFFS.md and MODELS.md lines. Then F1 task 3 (UI reason shown, retry for transient codes).
- Key files: `src/ingestion/language.py`, `src/ingestion/parser_base.py`, `src/config.py`, `src/api/ingest_job.py`, `src/web/templates/uploads.html`.
- Commands: `python -m pytest -o addopts= -q tests/test_language.py tests/test_scanned_gate.py tests/test_ingestion.py`, `python -m src.cli validate-benchmark`.
