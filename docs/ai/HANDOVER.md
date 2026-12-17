# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-17. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 to F5, F6 tooling, PR #86 (adversarial PDFs, DD-107), PR #88 (cap of 3 model calls, DD-108). Tag `v1.0-final` does not exist yet (needs Manish's yes).
- F7 items 1 and 4 are merged. Items 2, 3 and 5 are done on three local branches, all from `origin/main`. None is pushed.
- Item 2 on `feat/feedback` (DD-109): `POST /feedback`, migration 0005, `messages.request_id` and `rating`. Full suite there: 1033 passed, 2 skipped.
- Item 3 on `feat/no-network-test` (`f01dc90`): `tests/test_no_network.py` blocks outside sockets and DNS. Dense and agentic offline runs make no outside call. Tests 4 passed. It does not cover real models (F8) or the Postgres/Redis stack.
- Item 5 on `docs/handover-f7` (`e88903a`): `docs/ai/DEPENDENCIES.md` rewritten from `pyproject.toml`.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
- Merge note: all three branches edit this file. Keep the newest text when merging.
- Not measured: answer quality at cap 3 with a real model. That belongs to F8.
- Ask Manish before any push, PR or merge. Show the exact command first.
- F6 still open: Manish writes about 120 questions into `benchmark-final/questions.json`. Check with `validate-benchmark --final`.
- Next: push and open PRs for the three branches (after Manish's yes), add `DIFFS.md` and `MODELS.md` rows after each merge (PR #86 has no row). Then F8.
- Docker Desktop must run for the full suite (about 13 min).
- Commands: `python -m pytest -o addopts= -q 2>&1 | tail -8`, `python -m pytest -o addopts= -q tests/test_no_network.py`.
