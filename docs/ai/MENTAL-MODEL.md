# Mental model: the whole system in plain English

## What it is
You give it PDFs and ask a question. It finds the right passages, writes a
short answer, and shows the page each fact came from. If it cannot find
support, it says so instead of guessing.

In the web workspace you sign in and choose versions from your own PDF
library. PostgreSQL keeps the PDFs, indexes, and chat history. Redis queues
uploads so a worker can prepare the PDFs in the background. The API saves
the exchange and streams the verified answer to the browser. Open a citation
to see the page and the passage that supports it.

## The five ideas that matter
1. **Search twice, then sort.** It searches by meaning (bge-m3 embeddings) and
   by exact words (BM25). It merges the two lists with RRF: each list gives
   `1/(60 + rank)` points, and the points are added. Then a reranker reads each
   (question, passage) pair and sorts them properly.
2. **The model never sees page numbers.** Passages are labelled `[C1]`, `[C2]`...
   The model cites the labels. Code turns each label into the real page. So the
   model cannot invent a page.
3. **Refuse when unsure.** No evidence means no model call and a fixed refusal
   sentence. A failed verification also refuses.
4. **Newer wins, unknown refuses.** If two versions of a document disagree, it
   uses the newer one. If it cannot tell which is newer, it refuses.
5. **Measure honestly.** Tune on dev, test on eval, write the rule before the
   run, and report a confidence interval (paired bootstrap).

## Retrieval strategies

- **Dense** searches by embeddings. It is the CLI baseline.
- **Hybrid** combines embeddings and BM25 and reorders the results with a reranker.
- **Agentic** adds a planner, evidence checks, bounded refinement, and a
  verifier. It is the web default.
- **Adaptive** tries a verified hybrid answer first and runs the agentic
  loop when the first answer fails its checks.

## Where things live
| You want to change | Look in |
|---|---|
| A setting | `src/config.py` |
| Prompts | `src/generation/prompts.py` |
| Citations | `src/generation/citations.py` |
| Search | `src/retrieval/` |
| The agent steps | `src/agents/` and `src/pipeline.py` |
| PDF reading and OCR | `src/ingestion/` |
| Web pages and routes | `src/web/` and `src/api/app.py` |
| Accounts, jobs, and saved documents | `src/api/` and `src/storage/` |
| Running or recovering the stack | [Deployment runbook](../DEPLOY.md) |
| Trust boundaries and controls | [Security threat model](../SECURITY.md) |
| Benchmarks | `src/evaluation/`, `src/benchmark/`, `benchmark/` |

## Known weak spots (details in BUGS.md)

The CPU Compose mode uses stand-ins for local checks. A verifier can still
accept an answer that misses the question's premise. Verification failures
and crashes produce a refusal under the default policy. Use the cited pages
to check important answers. [Known bugs](BUGS.md)
