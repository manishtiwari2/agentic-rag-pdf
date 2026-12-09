# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-09. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Done on branch `feat/input-gate` (not pushed): DD-095..DD-100 in `docs/DESIGN_DECISIONS.md`; F1 task 1 (reject scanned PDFs).
- F1 task 1: `IngestionConfig.ocr` now `False` (DD-100); `--no-ocr` replaced by `--ocr`; error code `scanned_pdf` in `src/api/ingest_job.py`, `src/api/errors.py`, `src/web/templates/uploads.html`.
- Tests: new `tests/test_scanned_gate.py`; OCR tests now pass `ocr=True` explicitly.
- Gap: `pgvector` is not installed in this venv, so `tests/test_postgres_library.py` and DB tests did not run here.
- Next step: Manish approves the push, then PR. After merge: DIFFS.md and MODELS.md lines. Then F1 task 2 (`not_english`).
- Key files: `src/config.py`, `src/ingestion/parser_base.py`, `src/api/ingest_job.py`, `tests/test_scanned_gate.py`.
- Commands: `python -m pytest -o addopts= -q tests/test_scanned_gate.py tests/test_ingestion.py tests/test_ocr.py tests/test_cli.py tests/test_pipeline.py`, `python -m src.cli validate-benchmark`.
