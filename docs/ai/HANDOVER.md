# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-11-29. P8 merged as PR #65 at `e4eb72c`. The GPU smoke and model-backed benchmark are deferred. Their preparation is on `docs/gpu-validation`.
- `fix/adaptive-premise` addresses bug #14. The adaptive first pass checks the text of resolved citations using existing term and number coverage before it verifies the draft.
- Failed coverage routes to the existing agentic loop. Tests cover missing history, an uncited passage that can repair the draft, and a valid first pass. See DD-094 and `tests/test_agentic.py`.
- `python -m pytest -o addopts= -q tests/test_agentic.py tests/test_conflicts.py -k 'adaptive or evidence'` returned 18 passed on both Python 3.10 and 3.13. Ruff, the mypy baseline, and Bandit passed.
- Run `python -m src.cli run-benchmark --offline --system adaptive --split dev --out <fresh-dir>` on `e4eb72c` and the fix. Use `python -m src.cli compare-runs --baseline <before> --system <after> --split dev` for paired intervals.
- Both offline runs finished 33 dev questions. q057 now refuses, and all seven previously correct answers stayed correct. q061 went from a wrong answer to an extra refusal.
- `python -m src.cli validate-benchmark` returned `Benchmark OK.` After `docker info`, `python -m pytest --require-integration tests/test_api.py tests/test_postgres_library.py` returned 18 passed.
- `docker build --tag agentic-pdf-rag:adaptive-premise-ci .` and `python -m pytest tests/test_docker_image.py` with `RAG_TEST_DOCKER_IMAGE=agentic-pdf-rag:adaptive-premise-ci` passed.
- `python -m pytest -o addopts= -q --ignore=tests/test_api.py --ignore=tests/test_postgres_library.py --ignore=tests/test_docker_image.py` returned 850 passed, with the host OCR test skipped for absent Tesseract. The three test runs cover the suite.
