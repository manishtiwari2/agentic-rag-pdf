# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-23. Goal: final product for sir, due 27 Dec 2026. The demo is on Google Meet with `notebooks/colab_demo.ipynb`. Bugs 36, 32 and 37 (PR #115, DD-119) are merged: PG010 and PG025 pass twice; PG005 still fails on marker 01, now bug 43. PG050 to PG200 were not re-run. Bug 33 (PR #117, DD-120) is merged: LAY03 and NUM04 pass twice in the app; benchmark runs were not repeated. Next, in this order: 42, 43, with `docs/prompts/prompt.md`. Run only focused tests; CI runs the full suite.
- Paused: bugs 38 and 31 (laptop memory), on branch `fix/api-memory`, no code changed. The memory notes below are for them. Approved plan: `C:\Users\manis\.claude\plans\follow-rules-for-every-crispy-frog.md`. Stopped in its step 2 (measure). Show Manish the table before editing.
- Measured, no limit: imports and torch 237 MiB, embedder load brings it to 1723, reranker to 3152 (3106 after trim). Weights are 1082 MiB each (bf16); each tokenizer adds about 0.3 GiB. Load peak 5424 MiB (includes file pages).
- Measured in the stack, idle: `api` needs 3349 MiB (1594 of it in swap) with a 2560 limit; worker 163, ollama 897 (model not loaded), postgres 101, redis 41. Docker has 9943 MiB.
- So the limit is too small even before a question. Not proven: the exact OOM trigger, and what a question adds.
- Left to measure: reranker at batch 4, 8, 16 (`rr.py`; 20 long passages at batch 16 took over 50 s and did not finish), `MALLOC_ARENA_MAX=2`, worker while indexing, ollama with the model loaded, stack under load.
- Idea: both models could share one tokenizer (saves about 0.3 GiB). Three samples gave the same tokens, but `normalizer`, `pre_tokenizer` and `decoder` differ in the files, so prove it on real text first.
- Scripts: `output/qa/scripts/memory/` (`mem.sh` for the stack; `parts.py`, `tok.py`, `rr.py` run in a one-off container with the folder mounted at `/m`, the `agentic-pdf-rag_hf-cache` volume at `/data/hf`, `PYTHONPATH=/app`). Run long ones with `docker run -d`.
- Start: `API_PORT=8001 docker compose -f docker-compose.yml -f docker-compose.laptop.yml up -d` (add `--build` after a change; the build cache is empty, so it is slow). `api` exit 137 on 23 Dec was my `stop -t 5`, not an OOM.
- Same question again within minutes comes from the answer cache (about 0.02 s); that is not a second test pass. This `.venv` has no `testcontainers`, so 22 database tests skip. Also open: bug 26; F8 (funder deck slide 7) waits on real-model, Kaggle and laptop runs.
- Untracked, never stage: `HANDOFF.md`, `source/`, `output/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`, other `docs/prompts/` files. Ask before any push, PR or merge.
- CI audit skips CVE-2026-137940 (`pillow`, no fixed release); remove the skip when one ships.
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
