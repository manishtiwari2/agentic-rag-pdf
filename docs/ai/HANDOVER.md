# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-21. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Branch `fix/answer-style` (pushed, no PR yet): prompt-only change to `SYSTEM_PROMPT` rules 2 and 5 (`src/generation/prompts.py`). Brief: `docs/prompts/answer-style.md`. DD-116 (DD-077 was already taken), bug 27.
- Done: unit tests (210 targeted pass), `ruff check`, `validate-benchmark`. Full suite: 1062 passed, 2 skipped.
- Skipped: local replay of the 7 résumé questions (no Ollama running, no résumé PDF in the repo).
- Notebooks now clone tag `v1.2-answer-style` (the branch code; made for this test; the old tag `v1.1-demo` has the old prompt). After the check, delete the tag or point the notebooks back to a release tag.
- Next: Manish runs the Colab T4 check (`notebooks/colab_demo.ipynb` from this branch): ask the 7 questions, record time, answer, cited pages. Pass: all cited, refusal refuses, no new wrong facts, bug 26 not worse, latency within 20% of 2.1 / 2.1 / 5.8 / 8.2 / 1.2 / 2.9 s.
- If Colab fails: discard the prompt change and log the result in `docs/ai/BUGS.md` (row 27).
- Ask before any push, PR or merge. After merge: `docs/ai/DIFFS.md`, `docs/ai/MODELS.md`.
- Earlier state: F1 to F7 merged; tags `v1.0-final`, `v1.1-demo` pushed. F8 (funder deck slide 7) waits on real-model, Kaggle and laptop runs.
- Open: bug 26 (scholarship percentage misattributed in achievements).
- Untracked, never stage: `HANDOFF.md`, `source/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`, `docs/prompts/`.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
