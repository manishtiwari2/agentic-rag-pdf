# Approved changes log

One row per merged PR, newest at the top. Fill it in after the merge. Get the
hash with `git log -n 1 --oneline main`.

| Date | PR | Merge hash | What changed | Approved by |
|---|---|---|---|---|
| 2026-12-25 | #154 | 99655fd | Web UI refresh (DD-133): lighter colors, resizable side menu, library search and sort, account window. Tag `v1.12-demo` follows the notebook PR; not run on Colab | Manish |
| 2026-12-24 | #152 | 0851f0f | Colab setup installs `zstd` and warms the model (DD-132, bugs 49 and 50). Merged before the test jobs finished. Tag `v1.11-demo` | Manish |
| 2026-12-24 | #150 | 3d85a14 | 28 web UI fixes (DD-131) and new bug 47. Merged before CI finished. Tag `v1.10-demo` | Manish |
| 2026-12-24 | #132 | adc7f3f | Issue #53: `agents.max_loop_seconds`, an optional time limit for the agent loop, off by default (DD-130). Not in tag `v1.9-demo` | Manish |
| 2026-12-24 | #148 | 032affc | Bug 46: CI on `main` was red. Fixed the baseline tests, 2 mypy errors and `COLAB_REF`. No tag | Manish |
| 2026-12-24 | #146 | 5dd0a9a | Docs only: bug 26 did not reproduce on a fake résumé (stays open), and new bug 45 (short résumé rejected as not English). No tag; the Colab demo stays on `v1.9-demo` | Manish |
| 2026-12-24 | #144 | a3b64f6 | Bug 29: a citation names the page that holds the fact, not the whole chunk range (DD-129). PDFs uploaded before it must be uploaded again. Tag `v1.9-demo` is on this commit; the Colab demo clones it | Manish |
| 2026-12-24 | #142 | dd23d22 | Bug 34: a sideways page is turned upright before it is read (DD-128). Bug 35: SEC13 question changed. Tag `v1.8-demo` is on this commit; the Colab demo clones it | Manish |
| 2026-12-24 | #140 | 7228aca | Bug 40: on phones and at 200% zoom the source list opens above the Sources button (DD-127). Tag `v1.7-demo` is on this commit; the Colab demo clones it | Manish |
| 2026-12-24 | #138 | 0f3d5ea | Bug 30: a rejected PDF says why, with new codes `no_text_pdf` and `encrypted_pdf` (DD-126). Tag `v1.6-demo` is on this commit; the Colab demo clones it | Manish |
| 2026-12-24 | #136 | f08d187 | Bug 44: every HTTP request gets a new request ID, so questions work after a large upload (DD-125). Tag `v1.5-demo` is on this commit; the Colab demo clones it | Manish |
| 2026-12-24 | #133 | a4eefce | Bug 39: a reopened chat ticks only its own sources, and a new chat at most 20 (DD-124, migration `0006`). Not in tag `v1.4-demo` | Manish |
| 2026-12-24 | #130 | c363807 | Bug 41: Compose loads the model at start and never unloads it (DD-123). Not in tag `v1.4-demo`; the Colab demo already did this | Manish |
| 2026-12-24 | #128 | e434bc1 | The Colab demo clones tag `v1.4-demo` (on this commit), with the fixes for bug 43 and PR #124. Kaggle stays on `v1.2-answer-style` | Manish |
| 2026-12-24 | #126 | a937f44 | Bug 43: the app asks once more when the model refuses a code it was shown (DD-122). PG005 now passes. Not in tag `v1.3-demo` | Manish |
| 2026-12-23 | #124 | 9266ac4 | Formula errors stay inside the parser's error handling; fixes the CI failure after #120. Not in tag `v1.3-demo` | Manish |
| 2026-12-23 | #122 | 95fe48d | The Colab demo clones tag `v1.3-demo` (on this commit), with the fixes for bugs 36, 32, 37, 33 and 42. Kaggle stays on `v1.2-answer-style` | Manish |
| 2026-12-23 | #120 | 982aaf5 | Bug 42: the PDF parser writes fractions and roots on one line (DD-121). REAL04 now passes. Older PDFs must be uploaded again | Manish |
| 2026-12-23 | #117 | 86460b8 | Bug 33: code compares the table cells for highest, lowest and how much higher (DD-120). LAY03, NUM04 now pass | Manish |
| 2026-12-23 | #115 | c57227c | Bug 37: the answer no longer gives a citation tag in place of the value (DD-119). PG010, PG025 now pass; PG005 still fails (bug 43) | Manish |
| 2026-12-23 | #114 | d6fe8e5 | Bug 32: fewer wrong refusals (DD-118). Q11, Q12, NUM01, VER02, PERF02 now pass; PG005 still fails | Manish |
| 2026-12-23 | #113 | 86c6ebb | Bug 36: different sites are no longer reported as a conflict (DD-117). B02, B03, B05 now pass | Manish |
| 2026-12-22 | #112 | 2ab71c7 | REAL01 to REAL05 results (4 pass, 1 fail), new bug 42, fix prompt 5 updated. Docs only | Manish |
| 2026-12-22 | #110 | 6c879a9 | Final QA run: 179 cases, bugs 29 to 41, QA report and results, fix prompts in `docs/prompts/prompt.md`. Docs only | Manish |
| 2026-12-22 | #109 | a1b3213 | CI `quality` fixed: 9 mypy errors, `transformers` 5.25.0 on Python 3.11+, audit skips CVE-2026-137940 (`pillow`, no fixed release) | Manish |
| 2026-12-21 | #107 | 49577ca | Answer style: direct sentence, bullets and one marker per bullet in `SYSTEM_PROMPT` (DD-116, bug 27); demo notebooks clone tag `v1.2-answer-style` | Manish |
| 2026-12-21 | #105 | 9e1ca08 | UI refresh "Ink & highlighter": chat sidebar, source chips, upload in chat, safe answer renderer, citation side panel, two HTML fragment routes, DD-115; tag `v1.1-demo` on this commit | Manish |
| 2026-12-17 | #97 | 86d1c1d | Colab demo notebook with a `cloudflared` https link for sir's test slots (DD-111) | Manish |
| 2026-12-17 | #95 | b3f069d | 120 final questions written by Claude (DD-110), funder deck draft; tag `v1.0-final` on this commit | Manish |
| 2026-12-17 | #93 | e7539c4 | `DEPENDENCIES.md` refreshed from `pyproject.toml` (extras, groups, htmx licence, images) | Manish |
| 2026-12-17 | #92 | e5b60d3 | `tests/test_no_network.py`: offline dense and agentic runs with outside sockets and DNS blocked | Manish |
| 2026-12-17 | #91 | e8dce7a | Thumbs up/down tied to the request id: `POST /feedback`, migration 0005, `messages.request_id` and `rating`, chat buttons, DD-109 | Manish |
| 2026-12-15 | #86 | c30c5ae | 30 adversarial PDFs and `tests/test_adversarial.py`, parser and evidence fixes, DD-107 | Manish |
| 2026-12-16 | #88 | de878fa | Hard cap of 3 model calls per question (`agents.max_model_calls`): `BudgetedBackend`, reserved generator and verifier, rule fallbacks for helpers, adaptive refuses with `model_call_cap`, DD-108 | Manish |
| 2026-12-11 | #78 | bf2f677 | Qwen3-VL-4B pinned (Ollama tag, HF revision), `RemoteBackend` sends one image, DD-103 | Manish |
| 2026-12-15 | #84 | fecee29 | Laptop profile (`docker-compose.laptop.yml`, bf16 retrieval models), demo seed script, `run-benchmark --llm-url/--figures`, Kaggle notebook, DD-106 | Manish |
| 2026-12-15 | #82 | a1a3c5f | Final benchmark: ten licence-clean PDFs with manifest, `figure` question type, `validate-benchmark --final`, empty questions file, DD-105 | Manish |
| 2026-12-12 | #80 | 101cfe3 | Figure captions at upload: Docling pictures cropped, described by the VLM, stored as `figure` chunks (off by default, max 8 per PDF), DD-104 | Manish |
| 2026-12-09 | #75 | 3a071bc | Docling table parser (`ingestion.parser="docling"`), pdfplumber text and fallback, DD-096 | Manish |
| 2026-12-09 | #73 | 685b1a0 | Retry for uploads that failed from `job_timeout` or `worker_failed`, DD-102 | Manish |
| 2026-12-09 | #71 | 9cfd5ea | Reject non-English PDFs (`not_english`), English letter-group check, DD-101 | Manish |
| 2026-12-09 | #69 | 082c804 | Reject scanned PDFs (`scanned_pdf`), OCR off by default, DD-095 to DD-100 | Manish |
| 2026-12-09 | #67 | 00f3345 | Final product gap audit, phase plan and draft DD-095 to DD-099 | Manish |
| 2026-11-28 | #64 | 9c313c0 | Docker deployment, pinned models and dependencies, and PostgreSQL recovery | Manish |
| 2026-11-28 | #63 | 80a6cae | Reused ingestion process, batched embeddings, cached and streamed verified answers, and latency metrics | Manish |
| 2026-11-27 | #62 | 98ff9e9 | Evidence checks, opt-in adaptive retrieval, and cited table arithmetic | Manish |
| 2026-11-27 | #61 | f1d9716 | Authenticated web workspace and highlighted PDF citations | Manish |
| 2026-11-27 | #60 | 005b7a8 | Authenticated FastAPI, background ingestion, and SSE questions | Manish |
| 2026-11-27 | #59 | 6d0af06 | Postgres storage, pgvector search, and persistent PDF indexing | Manish |
| (next) | | | AI workflow docs (`CLAUDE.md`, `docs/ai/`) | Manish |
| before 2026-11-26 | #56 | c5b40aa | Basic prompt-injection guard | Manish |
| before 2026-11-26 | #55 | 83e7c1a | Contributor guide for issues #53, #54, #46 | Manish |
| before 2026-11-26 | #52 | 3444f20 | Fixed stale claims in README, TRADEOFFS and STATUS | Manish |

Earlier history: `git log --merges -n 20 --oneline`.
