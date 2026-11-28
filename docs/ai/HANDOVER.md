# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-11-28. The production goal and phase list are in `ROADMAP.md`. The full brief is in local `source/PRODUCTION-PROMPT.md`.
- `feat/p8-ci` is based on PR #64 merge `9c313c0`. P8 changes are local.
- P8.3 adds a five-command CPU web quick start, `docs/DEPLOY.md`, `docs/SECURITY.md`, and the deployment diagram in `docs/ARCHITECTURE.md`. See DD-092.
- `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build --wait --wait-timeout 900` reached readiness in a disposable project with its own `.env` and port.
- A new account uploaded a PDF and got a streamed answer and highlighted citation. An invalid upload returned 422. A second account got 404 on citation, search, and deletion.
- `python scripts/postgres_backup.py backup /secure/backups/rag.dump` and `python scripts/postgres_backup.py restore /secure/backups/rag.dump --database rag_restored` were rehearsed with the temporary archive and project. Switching databases and rotating both passwords preserved access.
- `python -m pytest --require-integration tests/test_compose_config.py tests/test_postgres_backup.py tests/test_api.py tests/test_postgres_library.py tests/test_benchmark_smoke.py` returned 24 passed. `python -m src.cli validate-benchmark` returned `Benchmark OK.`
- P8.2 full suites passed on Python 3.10 and 3.13 with 865 passes and 87.74% coverage each. Run `uv run --no-sync pytest --require-integration --cov=src --cov-fail-under=85` after `docker info`.
- Next is P8.4, the small Locust load script from the Phase 8 brief.
