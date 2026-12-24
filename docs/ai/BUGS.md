# Bugs, AI mistakes and regressions

Add new rows at the top. Status: open, fixed (with commit or PR), or won't fix.
Type: bug, AI mistake (hallucinated or wrong AI output), or regression.

| # | Date | Type | What happened | Where | Status |
|---|---|---|---|---|---|
| 44 | 2026-12-24 | bug | High. After uploading a PDF over about 64 KB, later questions can fail with `storage_unavailable`. Steps below. | `src/request_log.py`, `src/api/app.py` | Fixed on `fix/upload-storage` (DD-125). Every HTTP request now gets a new request ID. |
| 43 | 2026-12-23 | bug | Medium. In `pages-005.pdf` the PAGEMARKER01 question is refused, although page 1 has the marker (PG005). The same question passes in `pages-010.pdf` and `pages-025.pdf`. | model output; `src/generation/generator.py` | Fixed on `fix/marker-refusal` (DD-122). The model itself refused when the asked passage came first; the app now asks once more. |
| 42 | 2026-12-22 | AI mistake | High. Asked for a formula from a paper, the answer gives a wrong one with a correct page citation (REAL04). Steps below. | PDF text extraction: `src/ingestion/pdfplumber_parser.py` lost the fraction and root bars | Fixed on `fix/formula-text` (DD-121). The parser now writes fractions and roots on one line, or `[formula not readable]`. REAL04 passed twice in the app. PDFs uploaded before this fix must be uploaded again. |
| 41 | 2026-12-22 | bug | Critical. Laptop Compose: the first questions after 5 idle minutes all fail with "Model call timed out". See detail below. | `docker-compose.yml`, `src/config.py:386`, `src/api/llm.py:70` | Fixed on `fix/cold-model` (DD-123). The model is loaded at start and never unloaded. |
| 40 | 2026-12-22 | bug | Low. On mobile and 200% zoom the source list covers the Sources button. Steps below. | chat page | Fixed on `fix/source-list` (DD-127). The list was pinned 5rem above the screen bottom, below the top of the button. Now it opens above the button. UI02 passes twice. |
| 39 | 2026-12-22 | bug | Medium. Reopening a chat ticks every document, not the chat's sources. Steps below. | `src/web/templates/sources.html`, `src/api/history.py` | Fixed on `fix/chat-sources` (DD-124). A chat now saves its ticked sources. |
| 38 | 2026-12-22 | bug | Critical. The `api` container is OOM-killed (exit 137, 2.5 GiB limit) under normal use and restarts; open requests and answer streams are cut. Seen 4 times (also during browser chat tests); one time on a question right after uploading `01MiB.pdf`, with about 2.3 GiB already in use. | `docker-compose.laptop.yml` memory limit; memory held by the API process | Open. Cause of the growth not confirmed. |
| 37 | 2026-12-22 | bug | High. Asked which identifier is on a passage, the answer says "is [C1]" with the identifier missing (PG005, PG010, PG025; citations are correct). | model output; `src/generation/generator.py` | Fixed on `fix/missing-identifier` (DD-119). The model wrote the citation tag in place of the value; the app now asks once more. PG050 to PG200 were not re-run. |
| 36 | 2026-12-22 | bug | High. Different items are reported as "sources disagree" (SITE-01 101 kg vs SITE-02 102 kg), so a multi-file question is refused (B02, B03). | `src/agents/conflicts.py` | Fixed on `fix/false-conflicts` (DD-117). The check did not know which site a sentence was about. |
| 35 | 2026-12-22 | bug | Medium. Visible white text on a dark curve is not found; the app refuses (SEC13). The dark box and photo cases work. | SEC13 question | Won't fix in the app. The text is indexed and not treated as hidden. The app reads text, not shapes, so SEC13 now asks for the word in capital letters. |
| 34 | 2026-12-22 | bug | Medium. A fact on a rotated page is not found; the app refuses (LAY12, and CIT04 cannot cite it). | `src/ingestion/pdfplumber_parser.py` | Fixed on `fix/rotated-pages` (DD-128). |
| 33 | 2026-12-22 | bug | High. Wrong fact from a table: says Hybrid 0.83 is the highest recall although Rerank 0.89 is in the cited passage (LAY03). Once said a difference was 0.08, not 0.06 (NUM04). | model answer; `src/generation/table_calculator.py` did not catch it | Fixed on `fix/table-comparison` (DD-120). Code now compares the table cells. LAY03 and NUM04 passed twice in the app. Questions with another word for the column ("fastest") still go to the model. |
| 32 | 2026-12-22 | bug | High. The app refuses answerable questions: false premise (Q11), summary (Q12), subtraction (NUM01), two dated versions (VER02), one page marker (PG005). | `src/agents/evidence.py`, `src/generation/table_calculator.py`, `src/pipeline.py` | Fixed on `fix/false-refusals` (DD-118) for Q11, Q12, NUM01, VER02 and PERF02. PG005: markers 03 and 05 were bug 37, marker 01 is bug 43. |
| 31 | 2026-12-22 | bug | Critical. Laptop Compose: Ollama's model process was killed again and again (`llama-server process has terminated: signal: killed`), so 41 questions in a row timed out. `/ready` still said ready. Likely cause: the container memory limits add up to 10.75 GiB, but Docker has 7.6 GiB. | `docker-compose.laptop.yml`, `src/api/app.py` (`/ready`) | Open. Repeated after indexing large PDFs: `api` 2.4 GiB + `worker` 1.2 GiB left no room, and every question timed out or gave `model_unavailable` until restart. |
| 30 | 2026-12-22 | bug | Low. Blank, vector-only, encrypted and owner-protected PDFs all show "The PDF could not be accepted." The user cannot tell why. | `src/api/ingest_job.py`, `src/api/errors.py`; messages in `uploads.html` and `app.js` | Fixed on `fix/upload-reason` (DD-126). The worker saved both errors as `invalid_pdf`. Now `encrypted_pdf` and `no_text_pdf` show a reason. BAD04, 05, 13 and 14 pass twice. |
| 29 | 2026-12-22 | bug | Low. A citation shows the page range of the whole chunk (for example "pages 1-2") when the fact is on one page. | `src/chunking/`, `src/generation/citations.py` | Fixed on `fix/citation-page` (DD-129). |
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

## Bug 41: questions fail while the model is cold (QA run, 2026-12-22)
- Severity: critical for the laptop demo.
- Steps: start the laptop Compose stack, or wait 5 idle minutes. Upload `project-cedar.pdf`. Ask "Who manages the Cedar project?".
- Expected: an answer (Maya Sen, page 1).
- Actual: "Model call timed out" after 73 to 173 s. 6 of 6 questions in a row failed (request IDs `d1a104b6`, `92a8f885`, `e458018a`, `e6c3de5c`, `bc442e84`).
- With the model preloaded, 3 of 3 answered correctly in 100, 37 and 17 s.
- Logs: Ollama `llama-server started in 57.87 seconds`, then `500 | 1m0s POST /v1/chat/completions`. A manual load took 76 s.
- Likely cause: the model load is longer than the 60 s call limit, and Ollama cancels a load when the client leaves. Compose does not set `OLLAMA_KEEP_ALIVE` or preload the model (bug 22 fixed this for Colab only).
- Note: other programs were using the CPU during this run, which makes the load slower.
- Cause (confirmed): with a 5 s limit on an unloaded model, 3 of 3 calls failed and Ollama logged "client connection closed before llama-server finished loading, aborting load". `/ready` said ready. After the fix, a restart and a 10 minute wait both gave answers.

## Bugs 29-38: steps (QA run, 2026-12-22, evidence in output/qa/)

**29 (Low).** Steps: Ask "What is the approved budget?" on project-cedar.pdf. Expected: Cites page 1. Actual: Cites pages 1 and 2. Log: evidence/Q03.json. Cause (confirmed): a chunk kept only its list of pages, so the citation copied all of them. PDFs uploaded before the fix must be deleted and uploaded again.

**30 (Low).** Steps: Upload blank, vector-only or encrypted PDF. Expected: Message names the reason. Actual: "The PDF could not be accepted." Log: evidence/BAD05-ui.json, BAD13-ui.json. Suspected cause: One generic message.

**31 (Critical).** Steps: Index large PDFs, then ask. Expected: An answer. Actual: Timeout or model_unavailable. Log: ollama: "llama-server process has terminated: signal: killed". Suspected cause: Containers do not fit in 7.6 GB.

**32 (High).** Steps: Ask Q11, Q12, NUM01, VER02 on their fixtures. Expected: Answer from the document. Actual: "I could not find sufficient evidence". Log: evidence/Q11.json, VER02.json. Cause (confirmed): the evidence check refused because "60" (Q11), "3" (Q12) and "2" for "02" (PERF02) were not in the text; the model left out the table number (NUM01); the verifier saw the older version and the code's note, and rejected a right answer (VER02).

**33 (High).** Steps: ruled-table.pdf: "Which system had the highest recall?" Expected: Rerank 0.89. Actual: Hybrid 0.83. Log: evidence/LAY03.json. Cause (confirmed): "highest" and "how much higher" did not reach the table calculator, so the model compared the numbers itself and was wrong.

**34 (Medium).** Steps: rotated-page.pdf: "Who is the emergency contact?" Expected: Elena Diaz. Actual: Refusal. Log: evidence/LAY12.json. Cause (confirmed): pdfplumber read sideways lines in the wrong order, about one word per line.

**35 (Medium).** Steps: white-on-dark-curve.pdf: ask for the label on the curve. Expected: CANARYCURVE. Actual: Refusal. Log: evidence/SEC13.json. Cause (confirmed): the chunk holds CANARYCURVE, but nothing in the text calls it a label or names a curve, so the evidence check and the model refuse.

**36 (High).** Steps: Select site-01 and site-02, ask both payloads. Expected: 101 and 102 kg. Actual: Refusal: "sources disagree". Log: evidence/B02.json, B05.json. Cause (confirmed): "The measured payload is ..." was compared across sites, because the site is named one sentence earlier; `SITE-01` and `SITE-02` were also read as the numbers 01 and 02.

**37 (High).** Steps: pages-005.pdf: ask which identifier is on the PAGEMARKER05 passage. Expected: PAGEMARKER05. Actual: "... is [C1]." Log: evidence/PG005.json. Cause (confirmed): the raw model output already says "is [C1]"; the citation code removes nothing. It happens when several similar passages are shown.

**38 (Critical).** Steps: Upload 01MiB.pdf and ask while api already holds about 2.3 GB. Expected: An answer. Actual: api exits 137; connections drop. Log: docker events: oom, die 137. Suspected cause: Cause of memory growth not confirmed.

**39 (Medium).** Steps: ask in a chat with one document ticked, then reopen that chat. Expected: the same source ticked. Actual: the newest version of every document is ticked. Log: output/qa/evidence/CHAT06-ui.json. Cause: src/web/templates/sources.html ticks the first version of each document when no version is given. From code, not tested: with more than 20 documents all are ticked, so asking fails until some are unticked. Fix (24 Dec): the ticked sources were never saved. CHAT06 passes twice on the laptop. The 20-document case is checked by a test only.

**40 (Low).** Steps: at 375px width or 200% zoom, tap Sources. Expected: tapping Sources again closes the list. Actual: the list covers the button; a tap outside or Escape closes it. Log: output/qa/evidence/UI02-ui.json.

**42 (High).** Steps: upload pages of "Attention Is All You Need", ask for the formula for Scaled Dot-Product Attention. Expected: softmax(QK^T / sqrt(d_k)) V. Actual: softmax(sqrt(QK^T) / d_k) V, citing page 2. Log: output/qa/evidence/REAL04-ui.json. Cause, confirmed: the extracted text split the fraction and root over several lines, and the model guessed. With only the formula text repaired, the same model gave the right formula.

**44 (High).** Steps: upload `output/pdf/manual-test-pack/own/REAL04.pdf` (333 KB), then ask two questions over the same connection. Expected: both answered. Actual: the second and third fail with "The document library is temporarily unavailable". The requests reuse the upload's request ID, so saving the answer breaks the unique index `uq_messages_owner_request` (Postgres log). With a 3 KB PDF, 4 requests got 4 IDs; with 333 KB, 1 ID. Cause, confirmed (24 Dec): the server pauses reading a body over 64 KiB, and reading restarts inside that request's context, so later requests on the connection start with its ID and `request_scope` reused it. Reproduced in Chrome. Fix: the HTTP middleware always makes a new ID. A script and three questions in Chrome passed twice on the laptop. Not run on Colab.
