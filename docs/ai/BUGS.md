# Bugs, AI mistakes and regressions

Add new rows at the top. Status: open, fixed (with commit or PR), or won't fix.
Type: bug, AI mistake (hallucinated or wrong AI output), or regression.

| # | Date | Type | What happened | Where | Status |
|---|---|---|---|---|---|
| 28 | 2026-12-22 | regression | CI `quality` failed on `main` from 2026-12-11: 9 new mypy errors. The audit step after it was skipped and hid a flaw in `transformers` 5.24.1 (CVE-2026-145808). | `src/api/llm.py`, `src/api/settings.py`, `src/ingestion/docling_parser.py`, `uv.lock` | Fixed on `fix/mypy-new-errors`; `transformers` 5.25.0. Open: `pillow` 13.0.0 (CVE-2026-137940) has no fixed release, so the CI audit skips it; `src` does not use `ImageMath`. |
| 27 | 2026-12-21 | bug | Résumé skills answer copied PDF lines and put `[C1]` after every line, with no structure. | `src/generation/prompts.py` rules 2 and 5 | Prompt changed on `fix/answer-style`, DD-116. Fixed on `fix/answer-style`, DD-116. Unit tests pass. Colab T4 check passed: all cited, refusals kept, facts verified by hand, bug 26 did not show. Limit: the model often skips the opening sentence. |
| 26 | 2026-12-21 | bug | A live résumé achievements answer attached a 100% scholarship qualifier to two foundations when the PDF gave it for one. Repeated twice; a direct scholarship question separated the entries correctly. | `src/generation/prompts.py`, `src/agents/verifier.py` | Open. Local Qwen replay accepted the incorrect claim even with stricter prompt instructions. A per-claim prompt exceeded the local deadline. Exploratory changes discarded. |
| 25 | 2026-12-20 | bug | The live résumé demo refused coursework and a misspelled achievements question despite retrieved text, and treated a request to format a previous answer as a new document question. The local Qwen probe also returned an uncited project list. | `src/pipeline.py`, `src/chat/session.py`, `src/generation/generator.py` | Fixed on `fix/chat-answer-quality`, DD-114. Local probe and regression tests; GPU check pending. |
| 24 | 2026-12-19 | bug | Colab PostgreSQL was already running after apt installation. `pg_ctlcluster 16 main start` returned exit status 2 and stopped section 3 before database creation. | `notebooks/build_notebooks.py` | Fixed by checking the cluster status first, DD-113. |
| 23 | 2026-12-19 | bug | A warm model could take over 20 s to reply even when the prompt fitted its context. Two local Qwen3-VL calls were cancelled and retried at 20 s (1,039 and 946 prompt tokens, `truncated = 0`). | `src/api/llm.py` | Fixed on `fix/colab-question-timeout`, DD-112. The local probe took 53.10 s with the correct page and three HTTP requests. Colab confirmation pending. |
| 22 | 2026-12-17 | bug | Colab demo: every question failed with "Model call timed out". Loading the model takes over 20 s, the app stops waiting for a first reply at 20 s, and Ollama then cancels the load, so it never finished. Ollama also unloads after 5 idle minutes. | `notebooks/build_notebooks.py` (`OLLAMA`), `src/api/llm.py:50` | Fixed on `fix/colab-model-warmup`: `OLLAMA_KEEP_ALIVE=-1` and a load before the API starts. Docker Compose still uses the 5-minute default. |
| 21 | 2026-12-15 | bug | Text from a PDF could forge prompt structure: a `[C2]` line, a `QUESTION` line or a chat token went into the prompt unchanged, and a quoted `[C3]` would be cited to the wrong page. | `src/generation/evidence.py`, agent prompts | Fixed on `feat/adversarial-pdfs`, DD-107. |
| 20 | 2026-12-15 | bug | Hidden text (white, under 2 pt, off the page) was indexed and shown to the model. | `src/ingestion/pdfplumber_parser.py` | Fixed on `feat/adversarial-pdfs`, DD-107. Invisible render-mode text, pymupdf and docling are not covered. |
| 19 | 2026-11-28 | bug | The AI docs described signed cookies and fail-open verification after the web stack had switched to opaque database sessions and fail-closed defaults. | `docs/ai/ENV.template.md`, `docs/ai/MENTAL-MODEL.md` | Fixed in P8.3. The docs now describe the running stack and its settings. |
| 18 | 2026-11-28 | bug | The standalone generator fetched its default Hugging Face weights and tokenizer from a moving branch. | `src/generation/backends.py` | Fixed by pinning the default Qwen checkpoint in P8.1. |
| 17 | 2026-11-28 | bug | The PostgreSQL test fixture can pick up `public.alembic_version` and attempt to downgrade the app schema if it is run against a migrated database. | `tests/conftest.py` | Fixed in P8.2. Each module migrates a fresh database. A check against a migrated override preserved its version and data. |
| 16 | 2026-11-28 | bug | An answer could be saved and released after a selected source was deleted during generation. | `/ask` and `History.save` | Fixed in P6.2, DD-086. |
| 15 | 2026-11-28 | bug | The generation evidence budget omitted citation markers, separators and the truncation suffix. | `src/generation/evidence.py` | Fixed in P6.2, DD-086. |
| 14 | 2026-11-27 | bug | The adaptive stand-in verifier passed a current-employer excerpt for an unanswerable question about the previous employer. The agentic evidence controller refused it. | DD-084, dev question q057 | Fixed on `fix/adaptive-premise`. The cited evidence check routes q057 to an agentic refusal. See DD-094. |
| 13 | 2026-11-27 | bug | The dev scorer credited a table excerpt about S1 through S7 as the answer about S17. The excerpt omitted S17 and the correct six-year value. | DD-081, dev question q020 | Open. Check row grounding when scoring table answers. |
| 12 | 2026-11-26 | AI mistake | An AI review claimed a "shared reranker sigmoid bug" in all three repos. No sigmoid exists in our `src/reranking`. | `source/three-repo-comparison.md` | Closed: claim was false |
| 11 | 2026-11-26 | AI mistake | A commit and PR body got `Co-Authored-By` and "Generated with Claude Code" lines despite the global rule. | PR #52 | Rule now in `CLAUDE.md` |
| 10 | 2026-11-26 | bug | `src/config.py:4` names `tests/test_config.py`, which does not exist. | `src/config.py:4` | open |
| 9 | 2026-11-26 | bug | Refusal accuracy 0.000 in the hybrid stand-in run. | `src/config.py` | Open. DD-080 adds a floor for weak scores. Dev refusal accuracy was unchanged. |
| 8 | 2026-11-26 | regression | The always-on agent loop lowered faithfulness by -0.079 (CI -0.145 to -0.026). | `src/pipeline.py` agentic | open (ROADMAP P5) |
| 7 | 2026-11-26 | bug | Models reload on every Index click; the index is memory-only. | `src/chat/ui.py:98-99` | open (P2) |
| 6 | 2026-11-26 | bug | `DOCUMENT_TEXT_IS_DATA` is missing from the conflict and chat-rewrite prompts. | `src/agents/conflicts.py:308`, `src/chat/session.py:101` | open (P1) |
| 5 | 2026-11-26 | bug | No upload size, page or magic-byte check; OCR renders every image page. | `src/chat/ui.py:268`, `src/ingestion/parser_base.py:111-159` | open (P1) |
| 4 | 2026-11-26 | bug | No timeout on model calls and no wall-clock budget (max latency 140.8 s in the smoke run). | `src/generation/backends.py:276`, `src/pipeline.py:662` | open (P1) |
| 3 | 2026-11-26 | bug | Silent `except` returns empty text or tables. | `src/ingestion/pdfplumber_parser.py:142,189,197` | open (P1) |
| 2 | 2026-11-26 | bug | No logging anywhere in `src/`. | `src/` | open (P1) |
| 1 | 2026-11-26 | bug | Verifier fails open: an exception becomes "unavailable" and the answer is still served. | `src/pipeline.py:810-811, 942-946` | open (P1) |

P1 branch update (`fix/p1-rag-safety`, pending review): issues 1–6 and 10 have
local fixes. DD-076 records the defaults. Close the rows with the merge hash
after review.

Known flake: issue #46 (a test fails only on Python 3.10).
