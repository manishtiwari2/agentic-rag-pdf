# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-22. Goal: final product for sir, due 27 Dec 2026.
- QA run done: 153 Pass, 23 Fail, 3 Exploratory, 0 Blocked of 179 (REAL01-05 done). Report: `docs/ai/QA_REPORT.md`. Bugs 29-42 in `docs/ai/BUGS.md`.
- Next: fix bugs one per session with `docs/prompts/prompt.md`, starting at 38. Docker is 10 GB. Start with `API_PORT=8001`.
- PRs #110 and #112 (QA records) are merged; DIFFS and MODELS rows done. Bug 41 was first logged as 28. Ask before any push, PR or merge.
- Open: bug 26. F8 (funder deck slide 7) waits on real-model, Kaggle and laptop runs.
- Untracked, never stage: `HANDOFF.md`, `source/`, `output/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`, other `docs/prompts/` files.
- 2026-12-22, `fix/mypy-new-errors` (bug 28): 9 mypy errors fixed, `transformers` 5.25.0 on Python 3.11+. CI audit skips CVE-2026-137940 (`pillow`, no fixed release); remove the skip when one ships. Full suite 1048 passed, 9 skipped.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
