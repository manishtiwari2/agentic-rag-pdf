# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-11-28. The production goal and phase list are in `ROADMAP.md`. The full brief is in local `source/PRODUCTION-PROMPT.md`.
- `feat/p8-ci` is based on PR #64 merge `9c313c0`. P8.1 CI checks are recorded in DD-090.
- P8.2 adds automatic pgvector and Redis containers in `tests/conftest.py`. Each test module gets a fresh database and a role subject to row-level security. See DD-091.
- Install with `uv sync --locked --group quality --group integration --extra dev --extra api --extra postgres --extra faiss`.
- Run `docker info`, then `uv run --no-sync pytest --require-integration --cov=src --cov-report=term-missing --cov-fail-under=85`.
- Both Python 3.10 and 3.13 passed 865 tests at 87.74% coverage. Two tests skipped in each run for the separate image job and absent host Tesseract.
- `python -m pytest --require-integration tests/test_api.py tests/test_postgres_library.py tests/test_benchmark_smoke.py` passed 19 tests. The migrated override kept its data and version, and fixture teardown removed its test databases and roles.
- `python -m src.cli validate-benchmark`, Ruff, mypy baseline, Bandit, and the runtime dependency audit passed.
- `docker build --tag agentic-pdf-rag:p82-smoke .` passed. With `RAG_TEST_DOCKER_IMAGE` set to that tag, `python -m pytest tests/test_docker_image.py` passed.
- Next is P8.3, the README quick start, deploy runbook, threat model, and AI docs. The Phase 8 brief also calls for a small Locust script.
