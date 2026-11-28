# Handover (keep to 15 lines; overwrite each session)

- **Updated:** 2026-11-28
- **Goal:** make the repo production-ready (see `ROADMAP.md`; full brief in `source/PRODUCTION-PROMPT.md`, local only).
- **Branch:** `feat/p8-ci`, based on PR #64 merge `9c313c0`.
- DD-090 covers Ruff, a mypy regression baseline, Bandit, a locked runtime dependency audit, a coverage floor, a synthetic benchmark, and an image build job.
- Install CI tools with `uv sync --locked --group quality --extra dev --extra api --extra postgres --extra faiss`.
- `uv run --no-sync ruff check src scripts`, `uv run --no-sync python scripts/check_types.py`, the Bandit scan, and the pinned dependency audit passed. Mypy reported 83 existing diagnostics and zero new ones.
- `python -m src.cli validate-benchmark` and `python -m pytest tests/test_benchmark_smoke.py -q` passed.
- Python 3.13 `pytest -q --cov=src --cov-report=term --cov-fail-under=70` returned 847 passed, 4 skipped and 74.04% coverage. Focused Python 3.10 tests passed after moving the generator pin into config.
- `docker build -t agentic-pdf-rag:ci .` succeeded. With `RAG_TEST_DOCKER_IMAGE` set to the built tag, `python -m pytest tests/test_docker_image.py -q` returned 1 passed.
- With disposable database and Redis URLs set after `docker info`, `python -m pytest tests/test_api.py tests/test_postgres_library.py tests/test_benchmark_smoke.py -q` returned 18 passed on Python 3.10.
- With the same services, Python 3.13 `pytest -q --cov=src --cov-report=term --cov-fail-under=70` returned 864 passed, 2 skipped, and 87.74% coverage. The image smoke passed separately and the host OCR test requires Tesseract.
- P8.2 adds Testcontainers for PostgreSQL and Redis integration tests.
