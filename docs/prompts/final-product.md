# Final product plan (due 27 Dec 2026)

## Context
Sir's brief: a production-ready, local RAG app for English PDFs. No scanned PDFs. Tables and
images must be parsed properly. No paid tokens or cloud LLM calls. End with a funder pitch.
Inputs compared: sir's notebook `Local_Agentic_RAG_System_PDF.ipynb`,
`source/final-common-production-plan.md`, and `main` at `d7440c7` (P1–P8 done, DD-094 last).
Decisions made by Manish on 2026-12-09: Qwen3-VL-4B for all, Docling for tables, laptop
(16 GB RAM) for the demo and free Kaggle/Colab T4 for benchmark runs.

## What sir's notebook does
- `unstructured.partition_pdf(strategy="hi_res", infer_table_structure=True, extract_images_in_pdf=True)` (YOLOX layout).
- Tables: raw HTML → LLM writes a 1–2 line summary + Markdown table. Images: saved crops → VLM "describe this image".
- LLM/VLM: Gemma-4-E4B-it via LiteRT-LM (GPU, CPU fallback). OpenRouter cloud path also present (not allowed for us).
- Embeddings `all-MiniLM-L6-v2`, in-memory hybrid search (0.7 dense + 0.3 BM25), NLTK chunks 1000/200.
- LangGraph loop: retrieve → grade (yes/no per chunk) → generate → groundedness + relevance check → HyDE rewrite, max 3 loops.
- No evaluation set, no UI, no auth, no page-safe citations. Colab T4.

## Audit: main vs brief + common plan
| Area | Status on main | Evidence |
|---|---|---|
| Local LLM, no cloud | EXISTS: Qwen3-4B-Instruct-2507 via Ollama q4_K_M / vLLM; transformers NF4 in CLI | `src/config.py:99`, `src/api/llm.py`, `src/api/settings.py:21` |
| Retrieval | EXISTS: bge-m3, bge-reranker-v2-m3, pgvector/FAISS, BM25, exact RRF | `src/retrieval/*`, `src/storage/vector_store.py` |
| Agentic loop | EXISTS and stronger than sir's: planner, evidence, refiner, claim verifier (fail closed), conflicts, adaptive | `src/agents/*` |
| Citations | EXISTS: code-resolved pages, LLM never sees pages | `src/generation/citations.py` |
| Tables | PARTIAL: pdfplumber `find_tables`, Markdown chunks, header repeat, calculator. No captions, weak on borderless/merged cells | `src/ingestion/pdfplumber_parser.py:186`, `src/chunking/structure.py:225` |
| Images/figures | MISSING: ignored; only Tesseract OCR on image-only pages | `src/ingestion/ocr.py` |
| Scanned PDFs | PARTIAL: detected, but OCR'd instead of rejected | `src/ingestion/parser_base.py:306-340` |
| English only | MISSING: no language check | — |
| API, auth, RLS, rate limits, upload caps, sandbox, SSE, htmx UI | EXISTS | `src/api/*`, `migrations/` |
| Dedupe, delete, invisible-text strip | EXISTS | `src/api/jobs.py:49`, `src/storage/library.py:250`, `src/ingestion/normalization.py` |
| Failed-file retry | PARTIAL: `status=failed` + code, no retry button | `src/api/worker.py:102` |
| Hard cap on model calls/question | MISSING (counted, not capped) | `src/pipeline.py:1074` |
| User feedback (thumbs) | MISSING | — |
| Test set | WEAK: 76 Qs, 5 PDFs, 7 table Qs, 0 figure Qs, doc1 licence unknown, same-model judge | `benchmark/`, `src/evaluation/judge.py:118` |
| Real-model numbers | MISSING: GPU smoke/benchmark deferred | `docs/gpu-validation` branch |
| `docs/ai/DEPENDENCIES.md` | STALE: lists shipped packages as "roadmap" | — |

Out of scope (brief): Indian languages, OCR, multi-tenant cloud, connectors, vLLM batching tuning.

## Phases (one branch + PR each; one task per Sonnet prompt)
**F1 Input gate** (`feat/input-gate`)
1. Reject scanned PDFs with error code `scanned_pdf`; OCR off by default (flag kept). Reuse the detector in `parser_base.py`.
2. Reject non-English with `not_english`: stopword-ratio check on extracted text, no new dependency.
3. UI shows the reason on the failed file; add a "retry" action for transient codes only.

**F2 Docling tables** (`feat/docling-parser`) — needs approval to add `docling` to `DEPENDENCIES.md`
1. `src/ingestion/docling_parser.py` registered in `src/ingestion/parser.py` like the PyMuPDF backend; OCR disabled; models pinned and prefetched offline.
2. Map Docling tables to existing table objects → `render_table` Markdown (`parser_base.py:370`). Attach caption text to the table chunk in `structure.py`.
3. pdfplumber stays as fallback (`parser.backend` config). Fixtures: bordered, borderless, merged-header, multi-page table.

**F3 Figures** (`feat/figures`)
1. Take Docling picture items (bbox + caption); crop with `src/ingestion/render.py`; skip tiny/decorative images (size floor).
2. Caption in the arq worker with the VLM: prompt in `src/generation/prompts.py` with `DOCUMENT_TEXT_IS_DATA`; cache by image sha256.
3. New chunk type `figure` = caption + description, page from metadata. Citation opens the figure page.

**F4 Model switch to Qwen3-VL-4B-Instruct** (`feat/qwen3-vl`)
1. Pin HF revision + Ollama tag in `src/config.py`, `src/api/settings.py`, `.env.example`, compose. Update VRAM estimate and licence guard (CONSTRAINTS area: DD required).
2. `RemoteBackend` accepts an image (base64 `image_url` to local Ollama). Text path unchanged. No `trust_remote_code`.
3. Re-run dev benchmark offline smoke + real model; compare with `compare-runs`.

**F5 Laptop + Kaggle runtime** (`feat/laptop-profile`)
1. Compose CPU override fits ≤ 12 GB RAM on a 16 GB laptop; document it. Pre-ingested demo library.
2. `notebooks/kaggle_benchmark.ipynb` to run the full benchmark on Kaggle T4 (new executed record under `notebooks/runs/`).

**F6 Final test set** (`feat/final-benchmark`) — new folder `benchmark-final/`; old `benchmark/` untouched
1. 8–12 licence-clean English PDFs (CC-BY arXiv, public-domain government reports), with tables and charts; none used in tuning.
2. ~120 Qs: ≥30 table, ≥20 figure, ≥25 unanswerable/false-premise, rest text/multi-part. Human-written gold answer + gold page. dev/eval split; rule written before runs.
3. Scoring: deterministic (number/term match + page match), plus human audit of 20%. No same-model judge.

**F7 Common-plan leftovers** (`feat/hardening`)
1. Hard cap 3 model calls per question. 2. Thumbs up/down tied to request id. 3. Test that runs with outbound network blocked. 4. 30 adversarial PDFs (hidden text, delimiter breaks): 0 leaks. 5. Refresh `DEPENDENCIES.md`.

**F8 Final run + pitch** (`docs/final-pitch`)
1. Eval split on Kaggle T4 + laptop latency; save to `results/final-2026/`.
2. Funder deck: problem, live demo, trust claims (0 invented pages), numbers with 95% CI, ₹0 token cost, privacy (offline), roadmap.

Order by risk: F1 → F2 → F4 → F3 → F6 → F5 → F7 → F8. Cut F7 items first if late.

## Proposed DD entries (next free: DD-095)
- **DD-095 LLM:** Qwen3-VL-4B-Instruct (Apache-2.0) via Ollama q4 for answers and figure captions. Why: one model, text + vision, fits laptop RAM and T4. Alt: keep Qwen3-4B + separate VLM; Gemma-4-E4B (sir's); Qwen2.5-VL-3B (non-commercial). Check: dev paired bootstrap vs Qwen3-4B, figure-Q accuracy, VRAM/RAM measured.
- **DD-096 Table parser:** Docling (MIT, TableFormer), OCR off, pdfplumber fallback. Why: borderless/merged tables and captions; no AGPL. Alt: improve pdfplumber; unstructured hi_res. Check: cell-level match on 4 fixture tables; table-Q accuracy on F6 set; model licence confirmed.
- **DD-097 Image handling:** caption figures once at ingestion, store as `figure` chunks; skip decorative images; no image at answer time. Why: cheap queries, normal retrieval and citations still work. Alt: send page images at query time; ignore images. Check: ≥20 figure Qs; ingest time per figure on laptop.
- **DD-098 Hardware:** demo on 16 GB laptop CPU (Intel iGPU unused); benchmark on free Kaggle T4 (Colab as backup); DD-024 T4 budget kept. Why: ₹0 cost, real offline demo. Alt: paid L4/A10G. Check: laptop RAM peak ≤ 12 GB, p50 latency reported; never mix CPU and GPU numbers.
- **DD-099 Test set:** `benchmark-final/` as above, human gold, deterministic scoring + 20% human audit. Why: old set has 0 figure Qs and a same-model judge. Alt: LLM-generated Qs; reuse old set. Check: `validate-benchmark` style checker, licence recorded per PDF.

## Verification (per phase, from `docs/ai/CHECKLIST.md`)
- Targeted pytest per phase; full suite with `-o addopts=`; `docker info` before integration tests.
- `python -m src.cli validate-benchmark` and offline `run-benchmark` smoke on every PR.
- Real-model numbers only from Kaggle T4 runs, labelled as such.

## Rules for the implementing session (Sonnet)
- Read `CLAUDE.md`, `docs/ai/HANDOVER.md`, `docs/ai/CONSTRAINTS.md` first. Read this file once.
- Do one numbered task per prompt, in phase order. One branch and one PR per phase.
- Before F1 task 1: add the DD-095..DD-099 entries above to `docs/DESIGN_DECISIONS.md`.
- Ask Manish before adding `docling` or any package not in `docs/ai/DEPENDENCIES.md`.
- Ask before touching CONSTRAINTS areas (licence guard, VRAM budget, `benchmark/`, `results/`).
- Run `docs/ai/CHECKLIST.md` before saying done. Update `docs/ai/HANDOVER.md` at the end.
