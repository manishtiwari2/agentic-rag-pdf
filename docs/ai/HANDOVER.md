# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-21. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged PR #107 (`49577ca`): answer style prompt, DD-116, bug 27. `main` has it. Notebooks clone tag `v1.2-answer-style`; `v1.1-demo` has the old prompt.
- Tests: full suite 1062 passed, 2 skipped. Colab T4 check passed 2026-12-21 (all cited, refusals kept, facts checked by hand, bug 26 not seen, about 3 s or less).
- Limit: the model often skips the one-sentence opening. A later task could add an example answer to the prompt.
- 2026-12-22, `fix/mypy-new-errors` (bug 28): 9 mypy errors fixed, `transformers` 5.25.0 on Python 3.11+. CI audit skips CVE-2026-137940 (`pillow`, no fixed release); remove the skip when one ships. Full suite 1048 passed, 9 skipped.
- Ask before any push, PR or merge. DIFFS and MODELS rows for #107 are done.
- Earlier state: F1 to F7 merged; tags `v1.0-final`, `v1.1-demo` pushed. F8 (funder deck slide 7) waits on real-model, Kaggle and laptop runs.
- Open: bug 26 (scholarship percentage misattributed in achievements).
- Untracked, never stage: `HANDOFF.md`, `source/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`, `docs/prompts/`.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
