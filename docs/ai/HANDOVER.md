# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-16. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 to F5, F6 tooling, PR #86 (adversarial PDFs, DD-107). Tag `v1.0-final` does not exist yet (needs Manish's yes).
- Smoke test done: full suite passed, CPU profile built, all containers healthy. Offline stand-in models abstain with `evidence_insufficient` on real PDFs. A real answer needs the laptop profile or Kaggle (F8).
- F7 item 1 done on branch `feat/hardening` (DD-108): cap of 3 model calls per question, `agents.max_model_calls`.
- How: `src/call_budget.py` (`BudgetedBackend`, ContextVar budget). `run_question(seconds, work, calls)` opens it. Generator and verifier are reserved; planner, controller, conflict detector and rewriter fall back to rules when short.
- Adaptive refuses with `model_call_cap` if it cannot finish. The API turns the refinement counterfactual off. The cap is not in the index fingerprint.
- Tests: `tests/test_call_cap.py` (11). Full suite 1032 passed, 2 skipped. Ruff clean on changed files (2 old errors in `test_evaluation.py`, `test_hybrid.py`).
- Not measured: answer quality at cap 3 with a real model. That belongs to F8.
- Merged: PR #88 (the cap, `de878fa`) and PR #89 (log rows, `6128ec5`). PR #86 has no row in `DIFFS.md` yet.
- Untracked, never stage: `HANDOFF.md`, `source/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`. Ask before any push, PR or merge.
- F6 still open: Manish writes about 120 questions into `benchmark-final/questions.json`. Check with `validate-benchmark --final`.
- F7 item 5 done (2026-12-17, not committed yet): `docs/ai/DEPENDENCIES.md` rewritten from `pyproject.toml` (extras, groups, htmx, images). Docs only, no code.
- Next: F7 item 2 (thumbs up/down tied to request id), item 3 (network-blocked test). Then F8.
- Docker Desktop must run for the full suite (about 5 to 12 min). Commands: `python -m pytest -o addopts= -q 2>&1 | tail -8`, `python -m pytest -o addopts= -q tests/test_call_cap.py`.
