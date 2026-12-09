# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-09. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 tasks 1 and 2 (PR #69 scanned PDFs, PR #71 not_english), log PRs #70 and #72.
- F1 task 3 on branch `feat/retry-failed-upload` (not pushed): Retry for `job_timeout` and `worker_failed`, DD-102.
- How: `src/api/jobs.py` keeps the PDF for those codes (24 h), `retry_failed`, `can_retry` in job status; `POST /jobs/{id}/retry` in `src/api/app.py`; button in `uploads.html` and `app.js`.
- Tests: 4 new in `tests/test_api.py` (passed). Venv now has pgvector, testcontainers and the api extras; Docker Desktop must be running.
- Next step: Manish approves push and PR. After merge: DIFFS.md and MODELS.md lines. F1 is then done; next phase F2 (Docling) needs approval to add `docling`.
- Commands: `python -m pytest -o addopts= -q tests/test_api.py -k "retried or cannot_be_retried or same_file_again or keeps_its_pdf"`, `python -m src.cli validate-benchmark`.
