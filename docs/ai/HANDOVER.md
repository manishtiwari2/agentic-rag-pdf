# Handover (keep to 15 lines; overwrite each session)

- **Updated:** 2026-11-28
- **Goal:** make the repo production-ready (see `ROADMAP.md`; full brief in `source/PRODUCTION-PROMPT.md`, local only).
- **Branch:** `feat/p8-ci`, based on PR #64 merge `9c313c0`.
- DD-090 covers Ruff, a mypy regression baseline, Bandit, a locked runtime dependency audit, a coverage floor, a synthetic benchmark, and an image build job.
- Install CI tools with `uv sync --locked --group quality --extra dev --extra api --extra postgres --extra faiss`.
- `uv run --no-sync ruff check src scripts`, `uv run --no-sync python scripts/check_types.py`, the Bandit scan, and the pinned dependency audit passed. Mypy reported 83 existing diagnostics and zero new ones.
- `python -m src.cli validate-benchmark` and `python -m pytest tests/test_benchmark_smoke.py -q` passed.
- Python 3.13 `pytest -q --cov=src --cov-report=term --cov-fail-under=70` returned 847 passed, 4 skipped and 74.04% coverage. Focused Python 3.10 tests passed after moving the generator pin into config.
- Docker Desktop was stopped. Once it is running, use `docker info`, `docker build -t agentic-pdf-rag:ci .`, and `RAG_TEST_DOCKER_IMAGE` with `python -m pytest tests/test_docker_image.py -q`. Then run database tests with disposable PostgreSQL and Redis URLs.
- After P8.1 verification, P8.2 adds Testcontainers for PostgreSQL and Redis integration tests.
