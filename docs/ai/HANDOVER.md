# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-09. Goal: final product for sir, due 27 Dec 2026 (local, English only, no scanned PDFs, tables and images parsed, no cloud LLM, funder pitch).
- Done: gap audit of sir's notebook and `source/final-common-production-plan.md` against `main` at `d7440c7`. Plan written to `docs/prompts/final-product.md` on branch `docs/final-product-plan` (not committed yet).
- Decisions: Qwen3-VL-4B for answers and figure captions, Docling for tables (dependency not yet approved), 16 GB laptop demo, Kaggle/Colab T4 for benchmark runs.
- DD-095..DD-099 are drafted in the plan file. They are not yet in `docs/DESIGN_DECISIONS.md`.
- Previous state: P1-P8 merged; adaptive-premise fix merged as PR #66. GPU smoke and model-backed benchmark still deferred (`docs/gpu-validation`).
- Next step: commit the plan, then give `docs/prompts/final-product.md` to Sonnet. Start with the DD entries, then F1 task 1 (reject scanned PDFs) on `feat/input-gate`.
- Key files: `docs/prompts/final-product.md`, `src/ingestion/parser_base.py`, `src/ingestion/parser.py`, `src/config.py`, `src/api/llm.py`.
- Commands: `python -m pytest -o addopts= -q <targeted tests>`, `python -m src.cli validate-benchmark`, `python -m src.cli run-benchmark --offline --split dev --out <fresh-dir>`.
