# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-22. Goal: final product for sir, due 27 Dec 2026.
- QA run done: 149 Pass, 22 Fail, 3 Exploratory, 5 Blocked (REAL01-05) of 179. Report: `docs/ai/QA_REPORT.md`. Bugs 28-40 in `docs/ai/BUGS.md`.
- Next: fix bugs one per session with `docs/prompts/prompt.md`, starting at 38. Docker is 10 GB. Start with `API_PORT=8001`.
- QA records are committed on `test/final-qa`, not pushed. Merge to `main` before the fixes. Ask before any push, PR or merge.
- Open: bug 26. F8 (funder deck slide 7) waits on real-model, Kaggle and laptop runs.
- Untracked, never stage: `HANDOFF.md`, `source/`, `output/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`, other `docs/prompts/` files.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
