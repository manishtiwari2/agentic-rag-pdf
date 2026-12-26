# Which AI built what

This file tracks the AI coding assistants that wrote code. The models the app
runs (bge-m3, the reranker, Qwen3-4B) are in `docs/MODEL_SELECTION.md`, not here.

Add a row per merged PR. If no AI was used, write "none". A human
(Manish or Anuradha) reviews every change.

| Date | PR / task | Subsystem | AI tool and model | Human reviewer |
|---|---|---|---|---|
| 2026-12-25 | #154 | Web UI in `src/web`, file sizes in `src/storage/library.py`, email in `src/api/auth.py`, DD-133, tag `v1.12-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #152 | Colab and Kaggle Ollama setup, DD-132, tag `v1.11-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #150 | Web UI in `src/web`, `src/api/limits.py`, tests, DD-131, tag `v1.10-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #132 | Loop time limit in `src/config.py` and `src/pipeline.py`, tests, DD-130 (Anuradha's PR) | not stated | Manish |
| 2026-12-24 | #148 | CI fixes in `tests/test_hybrid.py`, `src/generation/citations.py`, `notebooks/build_notebooks.py`, bug 46 | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #146 | Bug 26 retest notes and bug 45 in `docs/ai/` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #144 | Cited page in `src/generation/citations.py`, `src/chunking/structure.py` and `src/agents/conflicts.py`, tests, DD-129, tag `v1.9-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #142 | Sideways pages in `src/ingestion/pdfplumber_parser.py` and `highlight.py`, test, DD-128, tag `v1.8-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #140 | Phone layout of the source list in `src/web/static/app.css`, test, DD-127, tag `v1.7-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #138 | Upload error codes and messages in `src/api/` and `src/web/`, tests, DD-126, tag `v1.6-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #136 | New request ID per HTTP request in `src/request_log.py` and `src/api/app.py`, test, DD-125, tag `v1.5-demo` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #133 | Saved chat sources in `src/api/history.py`, `src/web/`, migration `0006`, tests, DD-124 | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #130 | Model load in `docker-compose.yml`, compose test, DD-123 | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #128 | Own tag `v1.4-demo` for the Colab demo in `notebooks/build_notebooks.py` | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-24 | #126 | Second try after a refusal in `src/generation/generator.py`, tests, DD-122 | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-23 | #124 | Error handling in `src/ingestion/pdfplumber_parser.py`, `tests/test_safety.py` | Claude Code, Opus 5.6 | Manish |
| 2026-12-23 | #122 | Own tag for the Colab demo in `notebooks/build_notebooks.py` | Claude Code, Opus 5.6 | Manish |
| 2026-12-23 | #120 | Formula text in `src/ingestion/formulas.py` and `pdfplumber_parser.py`, tests, DD-121 | Claude Code, Opus 5.6 | Manish |
| 2026-12-23 | #117 | Cell comparison in `src/generation/table_calculator.py` and `generator.py`, tests, DD-120 | Claude Code, Opus 5.6 | Manish |
| 2026-12-23 | #115 | Second try when a tag replaces the value in `src/generation/generator.py`, tests, DD-119 | Claude Code, Opus 5.6 | Manish |
| 2026-12-23 | #114 | Number check, table calculator, verifier input, tests, DD-118 | Claude Code, Opus 5.6 | Manish |
| 2026-12-23 | #113 | Conflict check by identifier in `src/agents/conflicts.py`, tests, DD-117 | Claude Code, Opus 5.6 | Manish |
| 2026-12-22 | #112 | REAL01 to REAL05 run, QA report, bug 42 (docs only) | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-22 | #110 | QA run, test scripts, QA report, bug list and fix prompts (docs only) | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-22 | #109 | Type fixes in `src/api/llm.py`, `settings.py`, `docling_parser.py`, `uv.lock`, CI audit skip | Claude Code, Sonnet 5.6 | Manish |
| 2026-12-21 | #107 | `SYSTEM_PROMPT` rules 2 and 5, two tests, DD-116, notebook tag | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-21 | #105 | Web UI refresh: templates, `app.css`, `app.js`, fragment routes, DD-115 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-17 | #97 | `notebooks/colab_demo.ipynb`, DD-111 | Claude Code, Opus 5.5 | Manish |
| 2026-12-17 | #95 | Final questions (5 helper agents), funder deck draft, DD-110 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-17 | #93 | `DEPENDENCIES.md` refresh | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-17 | #92 | Network-blocked test `test_no_network.py` | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-17 | #91 | Thumbs up/down: `/feedback`, migration 0005, chat buttons, DD-109 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-15 | #86 | Adversarial PDFs, parser and evidence fixes, DD-107 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-16 | #88 | Model-call cap: `call_budget.py`, `BudgetedBackend`, helper fallbacks, `calls_skipped`, DD-108 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-11 | #78 | Qwen3-VL-4B pin and base64 image path in `RemoteBackend`, DD-103 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-15 | #84 | Laptop compose profile, `RAG_MODEL_DTYPE`, `seed_demo`, remote-model benchmark flags, Kaggle notebook, DD-106 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-15 | #82 | Final benchmark PDFs, manifest, `--final` check, `figure` question type, DD-105 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-12 | #80 | Figure captions at upload, `figure` chunk type, caption prompt, DD-104 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-09 | #75 | Docling table parser with captions and pdfplumber fallback, DD-096 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-09 | #73 | Retry failed uploads: kept PDF, `POST /jobs/{id}/retry`, Retry button, DD-102 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-09 | #71 | Input gate: non-English PDF rejection, DD-101 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-09 | #69 | Input gate: scanned PDF rejection, DD-095 to DD-100 | Claude Code, Sonnet 5.5 | Manish |
| 2026-12-09 | #67 | Final product plan (docs only) | Claude Code, Opus 5.5 | Manish |
| 2026-11-28 | #64 | Docker deployment and PostgreSQL recovery | Codex, GPT-6.2 | Manish |
| 2026-11-28 | #63 | Ingestion and answer performance | Codex, GPT-6.2 | Manish |
| 2026-11-27 | #62 | Agent quality and adaptive dev evaluation | Codex, GPT-6.2 | Manish |
| 2026-11-27 | #61 | Web workspace and PDF citation highlights | Codex, GPT-6.2 | Manish |
| 2026-11-27 | #60 | Authenticated API and ingestion worker | Codex, GPT-6.2 | Manish |
| 2026-11-27 | #59 | Postgres storage and persistent indexing | Codex, GPT-6.2 | Manish |
| (next) | AI workflow docs | `CLAUDE.md`, `docs/ai/` | Claude Code, Opus 5.5 | Manish |
| 2026-11 | #52 | Docs fixes | Claude Code, Opus 5.5 | Manish |

Work before November 2026 was not tracked per PR. To find it, see the PR
history on GitHub.

## Model routing (from the global rules)
- Default: Sonnet.
- Opus: architecture, complex planning, or bugs Sonnet failed to fix.
- Haiku: wide read-only searches (Explore agents).
