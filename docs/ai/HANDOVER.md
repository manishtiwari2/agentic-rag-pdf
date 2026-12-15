# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-15. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1, F2, F3, F4 and F6 tooling (PR #82, 10 PDFs in `benchmark-final/`). Log PRs up to #83.
- F5 (branch `feat/laptop-profile`, DD-106) is built and tested, not merged yet.
- F5 laptop: `docker-compose.laptop.yml` (real models on CPU, limits add up to 10.75 GiB, `RAG_MODEL_DTYPE=bfloat16` for embedder and reranker). Demo library: `DEMO_PASSWORD=... python -m src.api.seed_demo`.
- F5 Kaggle: `notebooks/kaggle_benchmark.ipynb` (from `build_notebooks.py`) serves Qwen3-VL with Ollama. `run-benchmark` got `--llm-url --llm-model --figures N`; `build_pipeline` takes a `captioner`.
- Not measured or run: laptop RAM peak and latency, and the Kaggle notebook. Both belong to F8. Tag `v1.0-final` does not exist; create it on the release commit before the Kaggle run (needs Manish's yes).
- Limits: Docling is not in the Docker image (no figure chunks on the laptop); `RemoteBackend` 20 s request cap is too short for a CPU caption.
- F6 still open: Manish writes about 120 questions into `benchmark-final/questions.json` (30 table, 20 figure, 25 unanswerable; 40% dev, 60% eval). Check with `validate-benchmark --final` (see `benchmark-final/README.md`).
- Next: finish the questions, F7 (hardening), F8 (final run and pitch). Docker Desktop must run for the full suite (about 12 min).
- Commands: `python -m pytest -o addopts= -q 2>&1 | tail -8`, `python notebooks/build_notebooks.py`, `python -m src.cli validate-benchmark`.
