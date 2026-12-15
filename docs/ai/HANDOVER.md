# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-15. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 (PR #69, #71, #73), F2 (PR #75), F3 (PR #80, figure captions), F4 (PR #78, Qwen3-VL-4B). Log PRs up to #81.
- F6 (branch `feat/final-benchmark`, DD-105) is the final test set. The tooling and the PDFs are done. The questions are not.
- Done: 10 licence-clean PDFs in `benchmark-final/documents/` (8 CC-BY papers, 2 NIST reports), `documents_metadata.json`, `README.md` (rules), empty `questions.json`.
- Done: `figure` question type, `validate-benchmark --final` (`check_final_set` in `src/benchmark/validate.py`), 9 tests in `tests/test_final_benchmark.py`.
- Tests: full suite 936 passed, 2 skipped (Docker up). Old `validate-benchmark` is OK.
- Not done: Manish writes about 120 questions with gold answers and pages (at least 30 table, 20 figure, 25 unanswerable; about 40% dev, 60% eval) into `benchmark-final/questions.json`.
- Helper: `python -m src.cli inspect-page --pdf benchmark-final/documents/<file>.pdf --page <n>`.
- Check: `python -m src.cli validate-benchmark --final --questions benchmark-final/questions.json --documents-dir benchmark-final/documents --manifest benchmark-final/documents_metadata.json` (fails on counts only until the questions exist).
- Open: keep or swap the 16 MB `streamingllm.pdf` (repo grows by 36 MB).
- Not done earlier: HF loader for Qwen3-VL, real-model benchmark and caption run (Kaggle T4, F8), Docling not in the Docker image.
- Next: finish the questions, then F5, F7, F8. Docker Desktop must run for the full suite (about 12 min).
