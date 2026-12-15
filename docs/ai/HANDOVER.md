# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-15. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 (PR #69, #71, #73), F2 (PR #75, Docling tables), F4 (PR #78, Qwen3-VL-4B). Log PRs #70, #72, #74, #76, #79.
- F3 (PR #80, DD-104, figure captions) is merged. Log PR is `docs/log-pr-80`.
- F3 how: with `ingestion.max_figures` above 0 (default 0 = off) and parser `docling`, each Docling picture of 72 pt or more is cropped (`crop_png` in `render.py`), described by the VLM (`FIGURE_SYSTEM_PROMPT`, `figure_captioner` in `api/llm.py`) and stored as a `figure` chunk (caption + description, page from metadata).
- F3 limits: cap 8 per PDF, no per-image cache (user choice). API turns it on with `RAG_MAX_FIGURES=8`. Docling is not in the Docker image yet. `RemoteBackend` 20 s request limit is too short for a CPU caption.
- F3 tests: `tests/test_figures.py` (13). Full suite 927 passed, 2 skipped. No real-model caption run yet.
- Not done earlier: HF loader for Qwen3-VL (CLI/Kaggle stays Qwen3-4B), real-model benchmark (Kaggle T4, F8), Ollama tag digest pin, Docling models not prefetched.
- Docker Desktop must be running for the full suite (about 12 min).
- Next step: F6 (`feat/final-benchmark`, DD-099), the final test set. Start a fresh session.
- Commands: `python -m pytest -o addopts= -q 2>&1 | tail -8`, `python -m src.cli validate-benchmark`.
