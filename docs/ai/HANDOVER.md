# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-17. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 to F5, F6 tooling, PR #86 (DD-107), #88 (call cap, DD-108), #89 and #90 (logs, handover), #91 (thumbs, DD-109, `e8dce7a`), #92 (no-network test, `e5b60d3`). Tag `v1.0-final` does not exist yet (needs Manish's yes).
- F7 is complete once PR #93 (item 5, `DEPENDENCIES.md`) is merged. Items 1 to 4 are merged.
- Item 2 (DD-109): `/ask` saves `X-Request-ID` on the answer row (`messages.request_id`). `POST /feedback {request_id, rating: up|down}` sets `messages.rating` in `History.rate`. Other user's or unknown id gives 404. Migration `0005_message_feedback`. UI: "Helpful" / "Not helpful" buttons in `chat.html` and `app.js`. Full suite: 1033 passed, 2 skipped.
- Item 3: `tests/test_no_network.py` blocks outside sockets and DNS. Dense and agentic offline runs make no outside call. It does not cover real models (F8) or the Postgres/Redis stack.
- Item 5: `docs/ai/DEPENDENCIES.md` rewritten from `pyproject.toml`.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
- Next: add rows to `docs/ai/DIFFS.md` and `docs/ai/MODELS.md` for PRs #86, #91, #92, #93 (one docs PR).
- Then F8: real-model run on Kaggle or laptop, and the funder pitch. Answer quality at cap 3 with a real model is not measured yet.
- Untracked, never stage: `HANDOFF.md`, `source/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`. Ask before any push, PR or merge.
- F6 still open: Manish writes about 120 questions into `benchmark-final/questions.json`. Check with `validate-benchmark --final`.
- Docker Desktop must run for the full suite. Command: `python -m pytest -o addopts= -q 2>&1 | tail -8`.
