# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-11. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 (PR #69, #71, #73), F2 (PR #75, Docling tables), F4 (PR #78, Qwen3-VL-4B). Log PRs #70, #72, #74, #76, and #79 for F4.
- F4 how: API default is Ollama `qwen3-vl:4b-instruct-q4_K_M`; vLLM uses `Qwen/Qwen3-VL-4B-Instruct` at revision `ebb281ec`. `RemoteBackend.generate(system, user, image=None)` sends a PNG or JPEG as a base64 data URL. DD-103.
- F4 tests: `tests/test_api.py` (image path, 4 new), `tests/test_compose_config.py` (pins match). Full suite 914 passed, 2 skipped.
- F4 offline dev smoke: identical to plain main apart from timings (stand-in numbers).
- F4 not done: `HuggingFaceBackend` cannot load Qwen3-VL (`AutoModelForCausalLM`), so the CLI/Kaggle default stays Qwen3-4B. No real-model run. Ollama tag not pinned by digest (`ollama show` after first pull).
- F2 not done: Docling models are not pinned or prefetched offline.
- Docker Desktop must be running for the full suite (about 6 to 13 min).
- Next step: F3 (figure captions, DD-097) uses the new `image` argument. Start a fresh session.
- Commands: `python -m pytest -o addopts= -q 2>&1 | tail -8`, `python -m src.cli validate-benchmark`.
