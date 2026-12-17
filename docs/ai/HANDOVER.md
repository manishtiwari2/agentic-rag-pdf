# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-17. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 to F5, F6 tooling, PR #86 (DD-107), PR #88 (call cap, DD-108), PR #89 (log rows). Tag `v1.0-final` does not exist yet (needs Manish's yes).
- F7 item 5 (refresh `DEPENDENCIES.md`) is committed on branch `docs/handover-f7` (`e88903a`), not pushed. It is not on `feat/feedback`.
- F7 item 2 done on branch `feat/feedback` (`1d3c0b3`, DD-109), not pushed: thumbs up/down tied to the request id.
- How: `/ask` saves `X-Request-ID` on the answer row (`messages.request_id`). `POST /feedback {request_id, rating: up|down}` sets `messages.rating` in `History.rate`. Other user's or unknown id gives 404. Migration `0005_message_feedback`.
- UI: "Helpful" / "Not helpful" buttons under each answer in `chat.html` and `app.js`.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
- Tests: `test_thumbs_rating_is_tied_to_the_request_and_its_owner` and `test_web_pages_use_saved_passages_and_escape_stored_content` pass. Full suite result for this branch not recorded here; run it before any PR.
- Merge note: `docs/handover-f7` and `feat/feedback` both edit this file. Keep the newer text when they meet.
- Untracked, never stage: `HANDOFF.md`, `source/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`. Ask before any push, PR or merge.
- F6 still open: Manish writes about 120 questions into `benchmark-final/questions.json`. Check with `validate-benchmark --final`.
- Next: F7 item 3 (test with outbound network blocked). Then F8 (real-model run and pitch).
- Docker Desktop must run for the full suite (about 5 to 12 min). Commands: `python -m pytest -o addopts= -q 2>&1 | tail -8`, `python -m pytest -o addopts= -q tests/test_api.py -k thumbs`.
