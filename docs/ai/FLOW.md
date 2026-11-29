# Flow: how data moves today

The authenticated web workspace uses FastAPI, Postgres, Redis, and an
OpenAI-compatible model server. The CLI and notebook can also run a local
pipeline for experiments.

## 1. Entry points
```mermaid
flowchart LR
  U[User] -->|python -m src.cli ask| CLI[src/cli.py]
  U -->|Sign in| UI[FastAPI workspace]
  UI --> LIB[Owner-scoped document library]
  LIB --> BP[build_pipeline]
  CLI --> BP
  BP --> D[Dense system]
  BP --> H[Hybrid system]
  BP --> A[Agentic system]
```
The web workspace defaults to the agentic strategy. Set
`RAG_RETRIEVAL_STRATEGY=adaptive` to try a verified hybrid answer first. The
CLI selects a strategy through its own configuration.

## 2. Ingestion (once per PDF)
```mermaid
flowchart LR
  PDF[Authenticated upload] --> V[Check type, size, and quota]
  V --> J[(PostgreSQL upload and job)]
  J -->|Enqueue owner and job IDs| A[Redis queue and arq worker]
  J -->|Recover work after queue failures| A
  A -->|Claim job and start ingestion| P[pdfplumber in ingestion subprocess]
  P -->|image-only page| OCR[Tesseract eng, 300 DPI]
  P --> N[Normalise, strip headers/footers]
  OCR --> N
  N --> C[Structure chunker: 1200 chars, 150 overlap]
  C --> E[bge-m3 embeddings]
  C --> S[(Postgres chunks and pgvector)]
  E --> S
```
The web library reuses saved vectors by owner, file hash, config fingerprint,
and code version. It builds BM25 from the versions selected for a question.
The worker marks a successful job **Ready** in the workspace. The local CLI
and notebook keep their indexes in memory.

## 3. Answering a question (agentic strategy)
```mermaid
flowchart TD
  Q[Authenticated question] --> OW[Check selected versions and quotas]
  OW --> CACHE{"Verified answer in Redis?"}
  CACHE -->|miss| PL[Planner splits multi-hop or comparison questions]
  CACHE -->|hit| SSE[Save the exchange and stream the answer]
  PL --> R[Hybrid retrieve: dense + BM25, RRF k=60]
  R --> RR[Reranker bge-reranker-v2-m3]
  RR --> EV{"Evidence coverage at least 0.5?"}
  EV -->|no, rounds left| RF[Refine: missing-term queries] --> R
  EV -->|sufficient| CF[Check conflicting sources]
  EV -->|insufficient, no rounds left| OUT[Refusal]
  CF -->|conflict resolved| G[Generate with C1 to Cn labels]
  CF -->|unresolved conflict| OUT
  G --> V{Verifier}
  V -->|failed, retry available| RG[Regenerate once with remaining evidence] --> V
  V -->|passed| CT[Attach resolved pages to the answer]
  V -->|unavailable or retry failed| OUT
  CT --> SSE[Save the exchange and stream the answer]
  OUT --> SSE
  SSE -->|Citation selected| VIEW[Open a cited page and highlight the stored passage]
```

## 4. State
- The API and worker read connection and deployment settings from the environment.
- PostgreSQL stores upload state, sessions, document versions, PDFs, vectors,
  and chat history. Owner-scoped operations use row-level security.
- Redis holds the ingestion queue, request counters, and cached verified answers.
- Each API process shares its embedder, reranker, and model client.
- The CPU Compose override uses offline stand-ins in the API and worker.
  The GPU configurations use Ollama or vLLM for generation.
- The pipeline records its per-question decisions in `AgentState`.

[Deployment runbook](../DEPLOY.md) · [Security threat model](../SECURITY.md)
