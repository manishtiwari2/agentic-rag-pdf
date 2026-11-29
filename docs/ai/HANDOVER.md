# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-11-29. The production goal and phase list are in `ROADMAP.md`. The full brief is in local `source/PRODUCTION-PROMPT.md`.
- `feat/p8-ci` is based on PR #64 merge `9c313c0`. P8 changes are local.
- P8.3 adds a five-command CPU web quick start, `docs/DEPLOY.md`, `docs/SECURITY.md`, and the deployment diagram in `docs/ARCHITECTURE.md`. See DD-092.
- `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build --wait --wait-timeout 900` reached readiness in a disposable project with its own `.env` and port.
- A new account uploaded a PDF and got a streamed answer and highlighted citation. An invalid upload returned 422. A second account got 404 on citation, search, and deletion.
- `python scripts/postgres_backup.py backup /secure/backups/rag.dump` and `python scripts/postgres_backup.py restore /secure/backups/rag.dump --database rag_restored` were rehearsed with the temporary archive and project. Switching databases and rotating both passwords preserved access.
- `python -m pytest --require-integration tests/test_compose_config.py tests/test_postgres_backup.py tests/test_api.py tests/test_postgres_library.py tests/test_benchmark_smoke.py` returned 24 passed. `python -m src.cli validate-benchmark` returned `Benchmark OK.`
- P8.2 full suites passed on Python 3.10 and 3.13 with 865 passes and 87.74% coverage each. Run `uv run --no-sync pytest --require-integration --cov=src --cov-fail-under=85` after `docker info`.
- P8.4 adds `scripts/locustfile.py` and the optional `loadtest` group. Run `uv run --locked --python 3.13 --group loadtest --extra dev locust -f scripts/locustfile.py --headless --host http://localhost:8000 --users 2 --spawn-rate 1 --run-time 25s --stop-timeout 10 --exit-code-on-error 1` against the disposable CPU stack's port.
- The live run logged 24 requests, four cited answers, and zero failures. A local HTTP 200 error stream recorded `/ask` failures and exited 1. `uv lock --check`, Ruff, Bandit, and benchmark validation passed.
- The P8 tasks are complete locally. Next is reviewing the branch and preparing the P8 pull request.
