# Design Decisions

## Purpose

This document records important architectural and engineering decisions for the Local Agentic RAG project.

Each decision should capture:

* what was chosen
* why it was chosen
* alternatives considered
* trade-offs
* how the decision will be validated

Decisions should be updated when benchmark evidence justifies a change.

---

# DD-001 — Modular Architecture

**Status:** Accepted

### Decision

Separate the system into independent modules:

```text
ingestion
chunking
embeddings
retrieval
reranking
agents
generation
evaluation
```

### Reason

The project needs to compare components independently and perform ablation experiments.

### Alternative

One monolithic notebook implementation.

### Trade-off

More files and interfaces, but significantly easier testing and experimentation.

---

# DD-002 — Notebook as Entry Point

**Status:** Accepted

### Decision

The Google Colab notebook is the primary user-facing entry point.

Core implementation should live under `src/`.

### Reason

The deliverable must be easy to run in Colab while remaining maintainable.

### Trade-off

Requires some duplication between notebook demonstration and library code.

---

# DD-003 — Local-Only Inference

**Status:** Accepted

### Decision

All generation, embedding, and reranking inference must run locally.

### Reason

The project explicitly targets free Colab and prohibits paid/cloud LLM inference.

### Alternative

Cloud APIs.

### Rejected because

They violate the project constraints.

---

# DD-004 — Small Local Generation Model

**Status:** Accepted

### Decision

Prefer a small instruction-tuned model capable of practical local inference.

Initial candidates:

```text
Qwen3-4B-Instruct-2507
Qwen2.5-3B-Instruct
Qwen2.5-1.5B-Instruct
```

### Reason

Free-Colab compatibility is a hard constraint.

### Validation

Compare answer quality, faithfulness, latency and peak VRAM.

---

# DD-005 — Embedding Model

**Status:** Experimental

### Initial candidate

```text
BAAI/bge-m3
```

### Reason

Designed for retrieval and supports broad text retrieval use cases.

### Validation

Compare retrieval recall and latency against any smaller candidate introduced later.

The final embedding model must be selected using benchmark evidence.

---

# DD-006 — Reranking

**Status:** Experimental

### Initial candidate

```text
BAAI/bge-reranker-v2-m3
```

### Reason

Reranking may improve retrieval precision after initial candidate generation.

### Validation

Compare:

```text
retrieval without reranking
vs.
retrieval with reranking
```

Measure both quality and latency.

---

# DD-007 — Dense + Lexical Retrieval

**Status:** Accepted for experimentation

### Decision

Test both semantic and lexical retrieval.

### Reason

Dense retrieval is strong for semantic similarity, while lexical retrieval can help with:

* exact terms
* names
* identifiers
* numbers
* technical terminology

### Validation

Compare dense-only, lexical-only where practical, and hybrid retrieval.

---

# DD-008 — Reciprocal Rank Fusion

**Status:** Initial candidate

### Decision

Use Reciprocal Rank Fusion as the initial deterministic method for combining retrieval results.

### Reason

It is simple, model-independent and easy to benchmark.

### Alternative

Learned score fusion.

### Trade-off

RRF may not be optimal but provides a strong, interpretable baseline.

---

# DD-009 — Structure-Aware Chunking

**Status:** Accepted

### Decision

Prefer chunks based on document structure and semantic boundaries instead of blindly splitting every N characters.

### Reason

PDFs contain:

* headings
* paragraphs
* sections
* lists
* tables

Preserving these boundaries can improve retrieval context.

### Trade-off

Parsing is more complicated than fixed-size chunking.

### Validation

Compare retrieval performance against a simple fixed-size baseline.

---

# DD-010 — Page Metadata Preservation

**Status:** Accepted

### Decision

Every chunk must retain its source page number.

### Reason

The final answer must provide useful citations.

### Required metadata

```text
document_id
page_number
chunk_id
section
```

This metadata must survive the complete retrieval pipeline.

---

# DD-011 — Explicit Agent State

**Status:** Accepted

### Decision

Represent agent execution using explicit state rather than hidden conversational state.

### Reason

Explicit state improves:

* debugging
* reproducibility
* observability
* testing

Example:

```text
query
query_type
retrieval_strategy
retrieved_chunks
evidence_status
iteration
draft_answer
verification_status
```

---

# DD-012 — Bounded Agent Loop

**Status:** Accepted

### Decision

Agentic retrieval must have a hard maximum number of iterations.

Initial value:

```text
MAX_RETRIEVAL_ITERATIONS = 2
```

### Reason

Prevents:

* infinite loops
* unpredictable latency
* excessive model calls

The value may be changed based on benchmark results.

---

# DD-013 — Baseline Before Agentic RAG

**Status:** Accepted

### Decision

Implement a simple dense RAG baseline before implementing the agentic system.

### Reason

Without a baseline, the value of agentic complexity cannot be measured.

---

# DD-014 — Evidence-First Generation

**Status:** Accepted

### Decision

The generator receives retrieved evidence explicitly and is instructed to answer from that evidence.

### Reason

The primary goal is grounded document QA rather than general chatbot behaviour.

### Failure behaviour

If evidence is insufficient, the system should abstain.

---

# DD-015 — Verification After Generation

**Status:** Experimental

### Decision

Test a verification stage that checks whether generated claims are supported by retrieved evidence.

### Reason

Generation quality alone does not guarantee grounding.

### Validation

Compare:

```text
generation
vs.
generation + verification
```

Measure:

* faithfulness
* hallucination rate
* citation correctness
* latency

---

# DD-016 — No External Knowledge During QA

**Status:** Accepted

### Decision

The answer-generation pipeline must not use web search or external knowledge retrieval.

### Reason

The benchmark evaluates understanding of the uploaded document.

### Exception

External resources may be used during development to obtain libraries, model documentation or benchmark metadata.

They must not supply answer content during evaluation.

---

# DD-017 — Configuration-Driven System

**Status:** Accepted

### Decision

Model names and important parameters must be configurable.

Configuration includes:

```text
models
chunk size
chunk overlap
top-k
rerank-k
retrieval strategy
temperature
max tokens
agent iteration limit
```

### Reason

Enables controlled experiments without modifying implementation code.

---

# DD-018 — Deterministic Components Where Possible

**Status:** Accepted

### Decision

Use normal deterministic code for deterministic operations.

Examples:

```text
ranking
metadata management
score fusion
citation formatting
configuration
result storage
```

Use LLMs only for tasks requiring semantic reasoning.

### Reason

Improves reliability, speed and debuggability.

---

# DD-019 — Evaluation Before Optimization

**Status:** Accepted

### Decision

Do not optimize components based only on intuition.

Changes should be evaluated against the benchmark.

### Reason

RAG systems often have non-obvious interactions between:

```text
chunking
retrieval
reranking
context size
generation
```

---

# DD-020 — Resource-Constrained Design

**Status:** Accepted

### Decision

Treat GPU memory and latency as first-class metrics.

### Reason

A theoretically stronger system that cannot reliably run on free Colab does not satisfy the project objective.

Every final experiment should report:

```text
peak VRAM
latency
model configuration
```

---

# DD-021 — Error Analysis

**Status:** Accepted

### Decision

Benchmarking must preserve per-question results.

### Reason

Aggregate scores cannot identify whether a failure came from:

```text
retrieval
reranking
context selection
generation
citation
verification
```

Error categories will guide future improvements.

---

# DD-022 — No Unnecessary Frameworks

**Status:** Accepted

### Decision

Use frameworks only when they provide clear value.

Prefer lightweight Python components where possible.

### Reason

The project should remain:

* understandable
* reproducible
* easy to run in Colab
* easy to debug

The implementation must not depend on a framework merely to call an LLM or perform simple retrieval.

---

# DD-023 — Final Decisions Must Be Evidence-Based

**Status:** Accepted

Initial choices are hypotheses.

After experiments, update this document with:

```text
Decision
Benchmark evidence
Observed trade-off
Final configuration
```

No component should remain in the final architecture solely because it was part of the original design.

---

# DD-024 — Qwen2.5-3B Cannot Be the Default Generator

**Status:** Accepted

### Decision

`Qwen2.5-3B-Instruct` may be benchmarked but must not be the default model.
The default generator must be Apache-2.0: `Qwen3-4B-Instruct-2507`, or
`Qwen2.5-1.5B-Instruct` in the low-memory configuration.

### Reason

License verification (`MODEL_SELECTION.md` 11.1, checked 2026-09-20) found
that `Qwen2.5-3B-Instruct` is released under `qwen-research`, which is
research/non-commercial only. Every other candidate in the pool is Apache-2.0
or MIT.

The project presents itself as open source. A default configuration that
downloads a research-only model hands every downstream user a licensing
problem they did not choose and probably will not notice.

### Trade-off

If the 3B model turns out to score best, the default is deliberately not the
highest-scoring option. The notebook must state that trade-off rather than
quietly selecting on score alone.

### Note

The restriction is per-checkpoint, not per-vendor. Other Qwen2.5 sizes are
Apache-2.0. Licences must be checked per model, not inferred from the family.

---

# DD-025 — Retrieval Metrics Are Scored at Page Level

**Status:** Accepted

### Decision

Ground-truth evidence is annotated and scored by **page**, not chunk ID.
`evidence_chunk_ids` remains an optional secondary annotation.

### Reason

Chunk IDs are a function of the chunking configuration. Scoring against them
would change the answer key whenever the chunker changes, making the
structure-aware vs. fixed-size comparison in DD-009 meaningless.

Page numbers are stable across configurations and are the unit the system
cites, so retrieval metrics and citation metrics share a scale.

### Consequence

A chunk spanning a page break counts as a hit for every page it covers.

---

# DD-026 — Both "Any" and "All" Recall Are Reported

**Status:** Accepted

### Decision

Report `Recall@K` (any gold page retrieved) and `Full-Recall@K` (all gold
pages retrieved). `Full-Recall@5` is the primary metric for `multi_hop` and
`comparison` questions.

### Reason

They are identical for single-evidence questions and diverge sharply on
multi-hop ones. A system that reliably finds one hop and never the second
scores 1.0 on the first metric and 0.0 on the second. Reporting only the
former would overstate exactly the capability the agentic loop is supposed to
provide.

---

# DD-027 — The Judge Is the Generator, and This Is Disclosed

**Status:** Accepted, with known limitation

### Decision

The LLM judge defaults to the generation model, because a second independent
judge does not fit in the Colab memory budget. Every judged metric is reported
beside a deterministic one, judge/deterministic disagreement is reported as a
number, and the disagreements are manually inspected.

### Reason

Self-grading biases judged scores upward and unevenly. The bias cannot be
removed under the local-only constraint, so it is measured and disclosed
instead of ignored.

### Alternative

A separate judge model, where hardware allows. The change in conclusions
between the two is the measured size of the effect.

---

# DD-028 — Confidence Intervals and Paired Tests Are Mandatory

**Status:** Accepted

### Decision

Every headline figure carries a bootstrap 95% CI. Every system-vs-baseline
claim uses a paired bootstrap over per-question differences. If the CI of the
difference includes zero, the result is reported as "no significant
difference", whatever the point estimate.

### Reason

EVALUATION_PROTOCOL section 26 already forbade overstating small differences
but named no method, which made the rule unenforceable. With 75 questions the
sampling error is roughly ±5 points — larger than most differences the
ablation study will produce.

---

# DD-029 — Unanswerable Questions Count Toward Headline Accuracy

**Status:** Accepted

### Decision

Unanswerable questions score 1 for abstaining and 0 for answering, and are
included in the headline accuracy figure. Accuracy is always reported with its
breakdown (all / answerable / abstention) and with the denominator for each.

### Reason

Excluding them would let a system with a serious hallucination problem post a
good headline number, since the questions that expose the problem would not be
counted.

### Trade-off

The headline figure mixes two scoring rules, which is why the breakdown is
mandatory rather than optional.

---

# DD-030 — Chunk Sizes Are Measured in Characters

**Status:** Accepted

### Decision

`chunk_size` and `chunk_overlap` are character counts, not token counts.
Roughly four characters per token.

### Reason

A token-based size binds the chunker to one specific tokenizer. `ARCHITECTURE.md`
section 4 requires the layers to be independently replaceable, and a chunker
that must load the generation model's tokenizer to decide where a paragraph ends
couples the two in a way that would have to be undone before any model
comparison in `MODEL_SELECTION.md` section 12.

### Trade-off

The character budget corresponds to slightly different token counts for
different tokenizers, so a context-window calculation needs the ~4x conversion
rather than being exact. That is the cheaper error: it is visible and constant,
where the coupling would be invisible and structural.

### Validation

`EXPERIMENT_PLAN.md` section 5.1 already requires a chunk-size sweep on the dev
set. It sweeps characters.

---

# DD-031 — The Generator Is Never Shown a Page Number

**Status:** Accepted

### Decision

Evidence blocks in the prompt carry a marker and text only. No page number, no
chunk id, no section title, no document name. The model emits markers such as
`[C1]`; `generation/citations.py` maps each marker back to the pages stored on
the chunk.

### Reason

DD-018 says deterministic operations stay deterministic code, and mapping a
marker to a page is a dictionary lookup. The stronger reason is structural: a
model that has never seen a page number cannot copy one incorrectly. Instructing
a 4B model not to write page numbers is a request it will mostly honour;
omitting them from its input is a guarantee.

Any page reference that does appear in generated text is therefore known to be
fabricated, and is counted and reported rather than trusted.

### Consequence

Out-of-range markers are **dropped, not repaired**. If the model writes `[C7]`
against a five-item list, no rule maps it to a real page without inventing
support the model never claimed. Dropped markers are counted so the rate is
visible.

### Validation

`tests/test_generation.py` asserts the rendered prompt contains no page
information, and that out-of-range markers are dropped rather than resolved.

---

# DD-032 — The Fixed-Size Baseline Does Not Record Sections

**Status:** Accepted

### Decision

`FixedSizeChunker` leaves `section` as `None`. Every other field DD-010
requires — `document_id`, `page_number`, `pages`, `page_span`, `chunk_id` — is
populated as normal.

### Reason

DD-009 claims structure-aware chunking beats fixed-size splitting, and the
fixed-size chunker exists to test that claim. A baseline that consulted headings
in order to label its chunks would already be partly structure-aware, and the
comparison would understate the difference it was built to measure.

### Trade-off

Citations from the fixed-size configuration name a page but not a section. That
is a real reduction in citation quality, and it is part of what the comparison
is measuring rather than a defect to be patched.

---

# DD-033 — The Default PDF Backend Is pdfplumber, Not PyMuPDF

**Status:** Accepted — resolved 2026-09-21

### Finding

PyMuPDF is AGPL-3.0 unless a commercial licence is purchased. It is the only
copyleft dependency in the Phase 1–2 stack; `numpy`, `faiss-cpu` and `pytest`
are BSD/MIT. `MODEL_SELECTION.md` section 11.3 lists the dependency audit as
outstanding, and this is its first result.

### Consequence

The project cannot describe itself as permissively licensed while depending on
PyMuPDF. Either the project accepts AGPL terms, or the parser is replaced.

### Mitigation already in place

All PDF-library use is confined to `src/ingestion/`, enforced by
`tests/test_architecture.py`, which fails if any other layer imports a PDF
library. Switching to `pypdf` (BSD-3-Clause) or `pdfplumber` (MIT) means adding
one parser class behind the existing `PdfParser` protocol and changing one
configuration value. Table detection and font-size metadata would need
reimplementing, which would weaken heading classification.

### Decision

`pdfplumber` (MIT) is the default parser. PyMuPDF remains available behind the
same `PdfParser` protocol as `ingestion.parser='pymupdf'`, for anyone who
accepts AGPL terms and wants its speed.

Chosen over `pypdf` (BSD-3-Clause) because pdfplumber preserves both
capabilities the structure-aware chunker depends on: table detection, so tables
still get their own chunk, and per-character font sizes, so heading
classification still works. pypdf would have cost both.

The full dependency chain is permissive: pdfminer.six (MIT), pypdfium2
(BSD-3-Clause / Apache-2.0), Pillow (MIT-CMU). The project is therefore free to
choose a permissive licence for itself.

### What it cost

pdfplumber reports words and lines rather than layout blocks, so
`pdfplumber_parser.py` groups lines into blocks itself, splitting where vertical
spacing or font size changes. That grouping is what lets the chunker tell a
heading from a paragraph, so it is a deliberate component rather than a detail
of the library.

Shared post-processing — header stripping, hyphen joining, page assembly, the
scanned and blank checks — moved into `parser_base.BaseParser`. It was inside
the PyMuPDF class, where a backend swap would have meant reimplementing the part
of ingestion that the page-attribution guarantees actually rest on.

### Validation

The ingestion test suite is parametrized over every installed backend, so the
two implementations cannot drift apart. On the demo corpus both produce
identical block structure, identical chunk counts and zero mis-attributed pages.
`tests/test_architecture.py` fails if any layer outside `src/ingestion/` imports
a PDF library.

### Residual wart

PyMuPDF remains a **test-only** dependency: `tests/pdf_fixtures.py` writes the
synthetic PDFs, and pdfplumber cannot write PDFs. It is in the `dev` extra, not
in the runtime dependencies, so it does not reach anyone who installs the
package. Removing it would mean generating fixtures with reportlab and dropping
the AES-256 encrypted fixture.

### Reason this was decided now

The choice was cheap today and would have been expensive after the benchmark had
been run against one parser's output.


---

# DD-034 — The Notebook Obtains `src/` by Cloning at a Pinned Ref

**Status:** Accepted — resolves `EXPERIMENT_PLAN.md` section 5.4

### Decision

The Colab notebook's setup cell clones this repository at a pinned tag or commit
and puts it on `sys.path`:

```python
!git clone --depth 1 --branch <tag> <repo-url> /content/agentic-pdf-rag
import sys; sys.path.insert(0, "/content/agentic-pdf-rag")
```

The pinned ref is recorded with every benchmark run, alongside the config
fingerprint that `RAGConfig.fingerprint()` already produces.

### Reason

`PROJECT_SPEC.md` section 12 requires the notebook to be a reproducible entry
point rather than the implementation. Three options were considered:

* **Clone at a pinned ref** — one source of truth; the code stays readable and
  editable inside the session, which matters while the project is still being
  developed; pinning makes a run reproducible.
* **`pip install git+...`** — cleaner import semantics, but reinstalls on every
  fresh runtime and makes editing a file mid-session awkward.
* **Write the files inline from notebook cells** — self-contained, but
  duplicates four thousand lines into the notebook and guarantees drift.

### Consequence

The notebook is not self-contained: it needs network access to the repository.
That is accepted, because it already needs network access to download model
weights from Hugging Face, so no new failure mode is introduced.

Unpinned cloning of the default branch is explicitly rejected. A benchmark run
that cannot say which commit produced it is not reproducible, which
`MODEL_SELECTION.md` section 15 requires.


---

# DD-035 — The Project Is Licensed Apache-2.0

**Status:** Accepted — resolves `README.md` section 20 and
`EXPERIMENT_PLAN.md` section 5.5

### Decision

Apache-2.0. `LICENSE` holds the licence text; `NOTICE` records the licences of
dependencies, model weights and (once Phase 0 chooses them) benchmark documents.

### Reason

Chosen over MIT for the explicit patent grant in section 3, which MIT does not
provide. It also matches the licence of the default model stack —
`Qwen3-4B-Instruct-2507` and `bge-reranker-v2-m3` are Apache-2.0 — so a user
reading the repository sees one set of terms rather than two.

The choice was only available because DD-033 replaced the AGPL-3.0 PDF backend.
Had PyMuPDF remained a runtime dependency, this decision would have been made
for the project rather than by it.

### Scope, stated because it is routinely confused

The project licence covers **this repository's code**. It does not cover:

* **Model weights**, downloaded at runtime under their own terms. `NOTICE`
  records them, and DD-024 keeps a non-commercially-licensed checkpoint out of
  the default configuration.
* **Benchmark documents**, not yet chosen. `BENCHMARK_SPEC.md` section 4
  requires a source URL and licence for each before release.
* **PyMuPDF**, which is AGPL-3.0 and remains available as an optional parser
  backend. Selecting it means accepting copyleft terms for the result. It is
  not installed by default.

### Copyright holder

The notice currently reads `The agentic-pdf-rag authors`, which is valid and
avoids asserting a legal name that has not been stated. Replace it with a
personal or organisational name if individual attribution is wanted; it appears
in `LICENSE` and `NOTICE`.

---

# DD-036 — Deterministic Correctness Is Token Overlap Plus Exact Numeric Agreement

**Status:** Accepted

### Decision

An answerable question is scored correct when **both** hold against the
reference answer (or any `alternative_answers` entry):

```text
token overlap  >= 0.6    share of the reference's content tokens present in the answer
numeric agreement        every number in the reference appears in the answer, exactly
```

`CORRECTNESS_OVERLAP_THRESHOLD` and the tokenizer live in
`src/evaluation/metrics.py` and are recorded in every result set.

### Reason

`EVALUATION_PROTOCOL.md` section 18 requires deterministic checks and forbids
relying entirely on a judge. Section 19.2 puts numeric agreement out of the
judge's reach specifically because telling 86.7 from 87.6 is the comparison
that matters most and the one a small model is least reliable at, so numbers
are a separate gate rather than tokens among tokens.

Overlap is **recall-oriented, not F1**. Reference answers here are a phrase and
system answers are extracted sentences; an F1 would mark a correct answer down
for the sentence it was extracted from.

The threshold was fixed before any results existed, per `EXPERIMENT_PLAN.md`
section 3: a threshold chosen after seeing the numbers is not a threshold.

### Known weakness

A system that emits the whole document scores well on overlap. That is why
`answer_chars` is recorded per question, why citation and faithfulness metrics
are reported beside correctness rather than folded into it, and why the judge
(DD-027) exists for the paraphrase case at all. It is a measured weakness, not
an unnoticed one.

### Consequence

The evaluation layer keeps its **own** stopword list and tokenizer, deliberately
separate from the one in `src/generation/backends.py`. A scorer sharing the
system's tokenizer flatters the system, and the scripted backend is one of the
systems this scorer grades.

---

# DD-037 — Faithfulness Is Two Numbers, and the Numeric One May Be Undefined

**Status:** Accepted

### Decision

```text
faithfulness_token     share of the answer's content tokens present in the retrieved evidence
faithfulness_numeric   share of the answer's numbers present in the retrieved evidence
```

`faithfulness_token` is the headline figure because it is always defined.
`faithfulness_numeric` is `null` when the answer contains no numbers.

### Reason

`EVALUATION_PROTOCOL.md` section 19.1 names the numeric measure explicitly as
the deterministic counterpart the judged faithfulness score must be reported
beside. But most answers contain no numbers, and returning 1.0 for those would
credit every number-free answer with perfect grounding — inflating the metric
exactly where it has no evidence. `BENCHMARK_SPEC.md` section 14 still requires
a faithfulness figure for every configuration, so a second, always-defined
measure is needed alongside it.

### Consequence

`unsupported_answer_rate` (section 13, over **all** questions) is derived from
these: an answer is unsupported when it carries no citation at all, or contains
a number absent from the evidence it was generated from.

---

# DD-038 — The Error Taxonomy Is an Ordered, Versioned, First-Match Rule Set

**Status:** Accepted

### Decision

Nine categories, tried in this order, first match wins:

```text
1  system-runtime      the run raised
2  retrieval           no gold page on the answer path
3  reranking           [reserved] a reranker had it and lost it
4  context-selection   retrieved, then dropped before the generator saw it
5  abstention          refused an answerable question, or answered an unanswerable one
6  hallucination       answered from evidence, with something the evidence does not say
7  citation            right answer, wrong pages
8  verification        [reserved] a verifier ran and did not pass
9  generation          terminal: had what it needed, still wrong
```

`ERROR_TAXONOMY_VERSION` is recorded with every result set, like
`ABSTENTION_PATTERNS_VERSION`.

### Reason

`EVALUATION_PROTOCOL.md` section 23 and `BENCHMARK_SPEC.md` section 20 both
require every failure to be categorised, and DD-021 says the point is diagnosis
rather than a score. A failure with two categories diagnoses nothing.

Ordering makes exclusivity **structural** rather than a property the predicates
happen to have: one `return`, so one category. The order is
most-upstream-cause-first, because a question whose evidence was never retrieved
is a retrieval failure whatever the generator then did with the wrong passages —
blaming the generator would point Phase 4 at the wrong component.

`generation` is terminal rather than a peer, so a failing record can never fall
through to no category at all.

### Reserved categories

`reranking` and `verification` describe components DD-013 deliberately leaves
out of the dense baseline. Rather than dropping them (both specifications name
them) or building the components early, each fires only for a system that
**declares the stage** in the record's `stages`. One taxonomy therefore serves
Phases 3, 4 and 5, and a test exercises the reserved rules against a synthetic
record without either component existing.

### Consequence

Blame follows the **answer path**, not the deeper probe of DD-039: a gold page
ranked eighth never reached the generator, so it is a retrieval failure and not
a context-selection failure.

---

# DD-039 — Retrieval Is Scored at Depth 10 by a Read-Only Probe

**Status:** Accepted

### Decision

`DenseRAGPipeline.retrieve(question, k)` ranks chunks without generating. The
harness calls it at depth 10 for the retrieval metrics, while the answer comes
from `ask()` at the configured `top_k` (5), untouched.

### Reason

`BENCHMARK_SPEC.md` section 10 requires Recall@10 and MRR@10, and defines them
over "the top K **retrieved chunks**" — the retriever's ranking, not the
generation context. With `top_k = 5` and no probe, Recall@10 would be a copy of
Recall@5 under a bigger name, and Phase 4 could not compare a hybrid system that
ranks deeper.

`ARCHITECTURE.md` section 26 requires benchmark instrumentation not to change
answer behaviour. The probe reads the index and returns; it mutates nothing. A
test asserts the stronger property directly: a harness-run `RAGResult` equals a
bare `pipeline.ask()` `RAGResult` on every field but the timings.

### Alternative rejected

Running the benchmark at `top_k = 10`. That changes what the generator sees,
which changes Baseline A into a different system.

### Consequence

`QueryableSystem` makes `retrieve` optional. A system without one is scored on
what its `ask` returned, and the shallower depth is recorded in the per-question
record's `capped_ks` rather than hidden.

---

# DD-040 — nDCG Is Reported Under Binary Relevance, and Labelled As Such

**Status:** Accepted

### Decision

`ndcg_at_10` is computed with binary gains and every record carries
`ndcg_relevance_scale: "binary"`.

### Reason

Both specifications condition nDCG on graded labels — "Use nDCG when graded
relevance labels are available" (`BENCHMARK_SPEC.md` section 10), "Where graded
relevance is available" (`EVALUATION_PROTOCOL.md` section 17). This dataset has
none: `evidence_pages` is a set, not a ranking. Reporting the figure silently
would pass a binary computation off as the graded one the specs describe;
omitting it entirely would discard a usable secondary diagnostic. Labelling it
does neither.

---

# DD-041 — The Judge Is Optional, Off by Default, and a Skip Is Never a Zero

**Status:** Accepted — implements DD-027

### Decision

`--judge` enables it. Nothing the Phase 3 exit criterion asks for depends on it.
Every failure path — no model, no `transformers`, a refusal to load, an
unparseable reply, the offline scripted backend — records `judge_skipped: true`
with its reason and leaves the judged fields `null`. The run continues.

### Reason

DD-027 already established that the only judge fitting the memory budget is the
generator grading itself. A harness whose headline figures depended on that
would be reporting a bias as a result. And a judged metric defaulting to 0 on a
skip is worse than no metric: it is a number that looks like a measurement.

### What is recorded

The fixed prompt, the scale, the model id, the parse-failure rate
(`EXPERIMENT_PLAN.md` section 4 names unreliable structured output from a small
model as a likely risk and asks for it to be measured), and — section 19.1's
second mitigation — the **judge/deterministic disagreement rate**.

### Scope

The judge never decides abstention, numeric agreement or retrieval metrics
(section 19.2). A test asserts that `src/evaluation/judge.py` does not so much
as import the abstention detector.

---

# DD-042 — Citation Completeness Is Sentence-Level Marker Coverage

**Status:** Accepted

### Decision

```text
citation precision          cited pages that are gold / cited pages
citation completeness       answer sentences carrying a marker / substantive sentences
citation any-correct        1.0 when at least one cited page is gold
citation gold-page recall   gold pages cited / gold pages
```

Pages come from `Citation.pages` and are never re-read out of the answer text.
Precision is `null`, not 0.0, when nothing was cited.

### Reason

`EVALUATION_PROTOCOL.md` section 22 asks whether an important claim is missing a
citation and then concedes that claim-level evaluation needs a manually reviewed
sample. Sentence-level marker coverage is the deterministic proxy, and is
labelled as a proxy rather than presented as claim-level scoring.

Reading pages from the answer text would measure a fabrication: DD-031 means the
generator has never been shown a page number, so any it writes is invented.
Those mentions are counted separately as `fabricated_page_mentions`.

Precision over an empty set is undefined, not zero; averaging it as zero would
conflate "cited badly" with "did not cite". `citation any-correct` **is** 0.0 in
that case, because `EXPERIMENT_PLAN.md` section 3 sets a stopping rule on it and
an uncited answer fails that rule.

---

# DD-043 — Abstention Is Scored From the Answer Text, With the Self-Report Beside It

**Status:** Accepted

### Decision

The harness calls `src/generation/abstention.py::is_abstention` on the answer
text. `RAGResult.abstained` — the system's own flag — is recorded beside it as
`self_reported_abstention`, with `abstention_agrees_with_self_report`.

### Reason

`BENCHMARK_SPEC.md` section 13.2 requires abstention to be detected from the
answer text rather than from system self-report. Grading a system on its own
flag lets the system decide its own abstention accuracy.

Reusing the existing detector rather than writing a second one is not
convenience: the patterns are versioned and must be fixed before the run, and
two copies would be two things to keep in step, with the copy further from the
generator drifting. A test in `tests/test_architecture.py` enforces that the
harness imports the detector and hard-codes no refusal phrase of its own.

### Consequence

A disagreement between the two is visible per question rather than silently
resolved in the system's favour.

---

# DD-044 — A Gold Page Is Lost "by the Reranker" Only If Reranker-OFF Would Have Kept It

**Status:** Accepted — changes DD-038's rule 2

### Decision

`reranking` fires when a gold page was in the top-k the reranker was handed —
what the generator would have received with the reranker off — and no gold
page is in the top-k it returned. The system reports that counterfactual itself
(`metadata["pre_rerank_pages"]`, beside `metadata["stages"]`), and the harness
reads it without knowing which system produced it.

A gold page that was only deeper in the pool and never promoted, or that fusion
dropped before the reranker saw it, is a `retrieval` failure. The taxonomy has
no fusion category, and fusion is part of the retrieval stage.

### Reason

DD-038 reserved `reranking` ("a reranker had it and lost it") but ordered it
*after* `retrieval`, whose trigger was "no gold page on the answer path". A gold
page the reranker pushes out is by definition missing from the answer path, so
rule 2 always fired first and rule 3 was unreachable. Phase 3 could not notice:
no system declared the stage and no caller ever passed the flag. Rule 2 now
excludes the reranker-lost case.

The counterfactual boundary is the one an ablation can check. "Reranker OFF"
(EVALUATION_PROTOCOL.md section 24) sends exactly the pre-rerank top-k, so every
question filed as `reranking` is one the OFF arm answers from a gold page.

### Consequence

`ERROR_TAXONOMY_VERSION` and `SCORING_RULES_VERSION` become `2026-09-23.1`. No
formula or threshold changed, and a record declaring no reranking stage is
classified exactly as before: `TestBaselineAIsUnchanged` re-runs Baseline A and
requires its stored per-question records, categories included.
`metrics.SCORE_COMPATIBLE_VERSIONS` records `2026-09-21.1` as score-compatible
on that evidence, so `results/baseline/` is compared as published rather than
regenerated.

---

# DD-045 — RRF With k = 60, Exact Arithmetic and a Fixed Tie-Break

**Status:** Accepted — implements DD-008

### Decision

`rrf(d) = sum 1/(60 + rank)` over the rankings containing `d`, summed as
`fractions.Fraction`. Scores are never read. Ties are broken by, in order: the
best single rank; the higher-priority ranking among those giving that rank
(`retrieval.retrievers` order, dense first); document position; chunk id.

### Reason

k = 60 is the value from Cormack et al. (2009) and is not tuned here: open
question 2 in `EXPERIMENT_PLAN.md` section 5 stays open until a dev-set sweep.
Exact arithmetic makes ties exact — ranks (1, 3) and (3, 1) are mathematically
equal, and with three or more rankings float addition would order them by
summation order. Every tie-break key is a function of the input rankings, so a
test can require the fused order to survive any rescaling, or replacement, of
the input scores.

### Alternative

Normalized score fusion, which needs dense and BM25 scores calibrated against
each other. `retrieval.fusion` is a field, so a second method is a
configuration change.

---

# DD-046 — Each Retriever Ranks to 20, and the Reranker Sees the Fused Top 20

**Status:** Accepted, untuned

### Decision

`retrieval.candidate_k = 20` and `reranking.candidates = 20`. With the reranker
off, the fused top 20 is the ranking, unchanged. The ranking never depends on
the `k` a caller asks for.

### Reason

The pool must be at least the harness's probe depth (10, DD-039), or Recall@10
would be capped. At twice that depth the reranker can promote from beyond depth
10. The pool is identical with the reranker on and off, so the ablation changes
one thing. Cost is linear in pool size: 20 cross-encoder pairs per question.

---

# DD-047 — The Paired Test's p-Value Is the One Its Percentile Interval Implies

**Status:** Accepted — implements DD-028

### Decision

2,000 resamples, seed 42, percentile CI (the 2.5th and 97.5th percentiles of
the resampled mean differences), exactly as EVALUATION_PROTOCOL.md 26.1 states.
The two-sided p-value is
`min(1, 2 * min(#{mean* <= 0} + 1, #{mean* >= 0} + 1) / 2001)`.

### Reason

Section 26.1 asks for a p-value and does not name a method. This one comes from
the same bootstrap distribution the CI is read from, so the two never disagree
about which side of zero a result is on. The +1 correction means a finite
resample cannot claim p = 0. Identical systems give exactly 1.0 and CI [0, 0];
the smallest reportable value is 2/2001. Both are tested as known answers.

The verdict follows the CI alone: zero inside the interval, including at its
boundary, means "no significant difference".

### Consequence

Per-question vectors are read from stored `per_question.json` records, so
Baseline A is compared as published. Records round to 4 dp, so a vector's mean
matches the summary figure to within 5e-5; a test holds it there.

---

# DD-048 — The Offline Reranker Is Term Coverage, and the Primary Metrics Were Named Before the Run

**Status:** Accepted, with known limitation

### Decision

`RAGConfig.offline()` reranks with `local/term-overlap-reranker`, which scores
each (query, passage) pair on the share of the query's distinct content words
the passage contains, plus half the share of its adjacent word pairs.

Declared before the Phase 4 run, per EVALUATION_PROTOCOL.md 26.2:

| | Primary | Secondary |
| --- | --- | --- |
| RQ1 (hybrid vs dense) | Recall@5 | MRR@10, Full-Recall@5 (multi) |
| RQ2 (reranker on vs off) | accuracy (all), faithfulness; latency as cost | Recall@5, MRR@10 |

### Reason

`--offline` has to run Baseline B end to end with no weights, just as it runs
Baseline A. The fallback is deliberately a different signal from BM25 (no IDF,
no TF saturation, no length normalization), so it actually reorders the fused
pool rather than restating one of its inputs.

### Limitation

It is not a cross-encoder. Any RQ2 finding measured with it is a finding about
it, not about `bge-reranker-v2-m3`, and its latency says nothing about the T4.

---

# DD-049 — BM25 With Whole Numbers, No Stemming, and No Zero-Score Hits

**Status:** Accepted

### Decision

Okapi BM25, k1 = 1.2 and b = 0.75, with Lucene's non-negative IDF. The tokenizer
lowercases, keeps `9.4` as one token and folds `1,200` to `1200`. There is no
stemmer and no stopword list. A chunk scoring 0 is not returned.

### Reason

Numbers and identifiers are what DD-007 adds a lexical retriever for, and
splitting `3.14` into `3` and `14` would give a lexical retriever the dense
retriever's weakness. IDF already drives a ubiquitous word towards zero, and a
stemmer would blur the exact-match signal. Ranking zero-score chunks would hand
fusion ranks decided by document order.

### Validation

`tests/test_hybrid.py` builds a parts-catalogue fixture: three distractors
carry identifiers one digit away and repeat every query word, and the target
states `884211` once. BM25 ranks the target first. The offline dense retriever
ranks it fifth, behind the near-identical identifiers.

---

# DD-050 — The Agentic System Is Baseline B's Retrieval Driven by an Explicit, Bounded Loop

**Status:** Accepted — implements EVALUATION_PROTOCOL.md section 9

### Decision

`AgenticRAGPipeline` (`retrieval.strategy = "agentic"`) subclasses Baseline B.
Retrieval, fusion and reranking are Baseline B's `_pools`, called once per query
the system issues. Chunking, evidence assembly, generation, citations and
abstention are the shared layers, unchanged. What it adds is the loop
planner → retrieval → assessment → refinement → context → generation →
verification, and the four components in `src/agents/`.

Each component is switched by one configuration field: `agents.planner_enabled`,
`evidence_controller_enabled`, `refinement_enabled` and `verification_enabled`.
A switched-off component is never built. Refinement is triggered only by the
controller, so switching the controller off also means a single round. With all
four off, the system answers exactly as Baseline B does: one query's ranking is
never re-scored.

Every loop has a cap from configuration: retrieval rounds
(`max_retrieval_iterations`, default 2), sub-queries (`max_sub_queries`, 3) and
regenerations (`max_regenerations`, 1). **The loop enforces each cap, not the
component.** A controller that asks for another round forever still stops. The
cap and whether it was hit are written into every trace.

The probe (DD-039) re-runs the retrieval loop without generating and returns
the final merged ranking. It is stateless, and `ask`'s context is the first
`top_k` of that ranking.

### Reason

EVALUATION_PROTOCOL.md section 10: change only the component under test. Reusing
B's retrieval makes agentic-vs-B the comparison that isolates the agent loop,
and one field per component makes the section 24 ablations configuration.

---

# DD-051 — The Planner Decomposes Multi-Hop and Comparison Questions by Clause, Original First

**Status:** Accepted, untuned

### Decision

The rule-based planner assigns one question type from ordered cue patterns:
comparison, multi_hop, numerical, definition, summary, else factual. It never
emits `unanswerable`, because rules cannot tell. Only `multi_hop` and
`comparison` questions are decomposed. Such a question is split on generic
clause boundaries (`;`, sentence breaks, `, and`, `and what/how/which…`,
`versus`, `compared to`, `differ from`), and lead-ins ("Combining", "Using
both") are stripped. The original question is always query 0, duplicates are
dropped, and the list is capped at 3.

Sub-query rankings, each Baseline B's reranked pool, are fused by the same RRF
the retrievers use (DD-045), with the original question first in priority. The
retrieval strategy is always executed as `hybrid`. An LLM planner's suggested
strategy is recorded and not acted on.

The LLM planner asks for a JSON plan. Invalid JSON or schema falls back to the
rules, with the failure counted (DD-055).

### Reason

Keeping the original first means decomposition can add evidence but cannot
lose the un-decomposed ranking. RRF across sub-queries puts each hop's best
chunks into the top k, which a single ranking by the whole question does not
guarantee. Fixing the strategy keeps RQ3 about decomposition and refinement,
not a retriever switch.

### Disclosure

The benchmark questions are in the repository and were visible while these
rules were written. The rules are generic English clause structure, not fitted
to any question, but that is a statement of intent, not a validation.

---

# DD-052 — Evidence Is Sufficient When Every Query Is Half-Covered and Every Question Number Is Present

**Status:** Accepted, untuned

### Decision

The rule-based controller calls the top-k context sufficient iff:

* for every query issued, at least `agents.sufficiency_threshold = 0.5` of its
  distinct content terms appear in the union of the context text, compared as
  crude suffix-stripped word forms; and
* every number in the original question appears in the context.

Sufficient → answer. Insufficient with budget left → retrieve again.
Insufficient at the cap, or with no new query to issue → **abstain** without
calling the generator (DD-014, ARCHITECTURE.md section 24).

The LLM controller returns section 12's JSON. Its sufficiency verdict decides,
and the budget rule is the same for both controllers.

### Reason

A question whose terms and figures are largely absent from the best evidence
the system can find is the case DD-014 says to refuse. 0.5 is a round number
set before any agentic result existed. The stemming was added while
smoke-testing on the synthetic fixture PDF, before any benchmark run, because
"embeds" did not cover "embedded". The threshold is to be swept only on
`--split dev` in Phase 6.

### Consequence

This is the only component that can move abstention on the offline stack, and
it can equally cause over-abstention. Both are measured over their own
denominators.

---

# DD-053 — Refinement Rewrites Each Under-Covered Query From Its Missing Terms

**Status:** Accepted

### Decision

Refinement is deterministic in every configuration. For each query below the
coverage threshold, plus the original question when a number was missing, the
refined query is up to two covered terms as topic anchors, then the missing
terms, then the missing numbers. A refined query whose term set matches one
already issued is dropped. If none remain, the loop stops with `no_new_query`
and abstains. New rankings join the RRF merge; earlier ones are kept.

`max_retrieval_iterations` counts total rounds, the first included.

When a second round ran, the pipeline also generates, diagnostically, from the
first round's context. It records `refinement_changed_answer`: whether that
draft differs from the draft generated from the final context. The diagnostic
call is counted in `diagnostic_model_calls`, never in `model_calls`, and never
reaches the answer.

### Reason

Section 13's first option, aimed at the gap the controller measured.
Re-running a query already issued cannot retrieve anything new. The
counterfactual is how open question 3 ("does iteration 2 ever change an
answer?") is answered, independently of what the controller or verifier then
did with the answer.

### Clarification (2026-09-24, issue #12)

A missing question number does not always produce a new query. The refined
query is at most two covered terms, then the missing terms, then the missing
numbers. For a question with two or fewer covered terms, that is the
question's own term set, so the dedup rule above drops it and the loop stops
with `no_new_query`. The code has always done this. A test in
`tests/test_agentic.py` expected `["latency 2019"]` for such a question, and a
malformed `or` clause hid the mismatch. The test was wrong, not the code, so
no stored result changes. The test now asserts `[]` for that case, and a
second test covers a question with enough anchors to yield a new query.

---

# DD-054 — Verification: Claim-Level Rules, One Bounded Regeneration, and a Counterfactual Taxonomy Rule

**Status:** Accepted — changes DD-038 rules 5 and 8

### Decision

**Rule-based verifier.** Each substantive sentence is a claim, and a claim is
supported when all three hold:

* it carries a resolvable marker, its own or the one closing its run of
  unmarked sentences;
* every number in it appears in the evidence it cites; and
* at least 0.5 of its word forms appear in that cited evidence.

`SUPPORTED` means every claim passes.

**Status mapping.** SUPPORTED → `passed`. UNSUPPORTED or UNCERTAIN → `failed`.
A verifier that raised, or an LLM verifier whose output did not parse, gives
`unavailable`. It is never `passed`, and there is no fallback to the rules,
because a substituted weaker check would report a verification that did not
happen.

**Action.** On `failed`, regenerate up to `max_regenerations = 1` times,
dropping the evidence the unsupported claims cited, and re-verify. If the
answer still fails, abstain. On `unavailable`, keep the answer, marked
unverified.

**Taxonomy.** The system reports its first draft as `metadata["draft_answer"]`,
which is what Verification OFF would return. The harness scores the draft with
the same rule as the answer. When a declared verifier turned a correct draft
into a wrong final answer, the record is filed as `verification`, not
`abstention` (rule 5 excludes it and rule 8 takes it). Separately, a
failed/unavailable verification makes a record a failure only when an answer
was returned: a verifier that refused an unanswerable question has done its job.

The harness now reads `verification_status` from the result's metadata.
Phase 3 hard-wired `not_run`, which no verifying system could have survived.

### Reason

Without the counterfactual, rule 8 is unreachable for the verifier's most
consequential mistake. A rejected correct draft becomes a refusal of an
answerable question, and rule 5 fires first. This is the same defect DD-044
fixed for `reranking`, fixed the same way.

### Consequence

`SCORING_RULES_VERSION` and `ERROR_TAXONOMY_VERSION` → `2026-09-23.2`. No
formula or threshold changed. For a record declaring no verification stage
every rule is as before, and `2026-09-23.1` is recorded as score-compatible.

### Clarification (2026-09-24, issue #12)

"Re-verify" applies to an answer, not to a refusal. A regeneration whose draft
abstains counts toward `regenerations_used`: it was a generator call. The loop
then stops without calling the verifier, because a refusal has no claims to
check. So the verifier is called once per generation that did not abstain,
which is not always `regenerations_used + 1`. The code has always done this. A
test assumed the `+ 1` formula and failed at a cap of 2, where the second
regeneration abstains. The test was wrong, not the code, so no stored result
changes.

---

# DD-055 — Offline Rule-Based Stand-Ins, LLM Fallbacks, Parse-Failure Rate and Model-Call Accounting

**Status:** Accepted, with known limitation

### Decision

`RAGConfig.offline()` sets the planner, controller and verifier to `"rules"`:
`local/rule-based-planner`, `local/rule-based-evidence-controller` and
`local/rule-based-verifier`. These names appear wherever a record names the
component that decided. `"llm"` components share the generator's backend, so
no second model is loaded, and they are refused on the scripted backend.

An unparseable LLM decision falls back to the rules for the planner and the
controller, and becomes `unavailable` for the verifier (DD-054). Every LLM
decision and parse failure is counted per question. The summary reports
`llm_parse_failure_rate` over all LLM decisions (EXPERIMENT_PLAN.md section 4).

`model_calls` counts generation-model invocations made by the system: planner,
controller, generator and verifier. Reranker passes are `reranker_calls`, and
diagnostic calls are `diagnostic_model_calls`. The summary's
`retrieval_iterations_mean` and `model_calls_mean` (EVALUATION_PROTOCOL.md
section 28) are read from any record that reports them. They are not an agentic
special case, and they are null for systems that report none.

### Limitation

Offline figures measure the stand-ins, not an LLM planner, controller or
verifier, just as DD-048's reranker finding is about the term-overlap
stand-in. The LLM paths are exercised only against canned outputs. Their
behaviour with a real model is unmeasured, and the parse-failure rate offline
is undefined (zero LLM decisions).

---

# DD-056 — RQ3, RQ4 and the Keep-or-Drop Metrics Were Named Before the Agentic Run

**Status:** Accepted — declared before `results/agentic/` existed

### Decision

Declared per EVALUATION_PROTOCOL.md 26.2, and recorded in
`statistics.PRIMARY_METRICS`:

| | Primary | Secondary | Cost |
| --- | --- | --- | --- |
| RQ3 (agentic retrieval on hard / multi-hop) | Full-Recall@5 (multi_hop + comparison), accuracy (multi_hop + comparison) — n = 15 | accuracy (all), Recall@5, MRR@10 | latency, model calls, iterations |
| RQ4 (verification vs unsupported answers) | unsupported-answer rate | false-answer rate, faithfulness, citation precision, `verification` category count | — |

**Keep-or-drop (EXPERIMENT_PLAN.md section 3).** The agentic system is kept
only if at least one of accuracy (all), faithfulness, citation any-correct or
abstention accuracy improves over **Baseline B** by a margin whose 95% CI
excludes zero. Baseline B is the decisive comparison because the agentic
system reuses B's retrieval, so agentic-vs-B isolates the agent loop.
Agentic-vs-A is reported beside it. Otherwise the report says the added
complexity did not pay for itself. The number of comparisons is reported.

"Difficult" questions are not a separate subset. `difficulty` is not in the
stored baseline records, so a difficulty subset could not be paired against
`results/baseline/` or `results/hybrid/` without regenerating them, and those
are fixed. multi_hop + comparison covers 7 of the 11 `hard` questions.

### Floors, stated in advance

* **RQ4 is expected to be unanswerable offline.** Both baselines'
  unsupported-answer rate is already 0.000 on the scripted backend, which
  copies its sentences verbatim out of the evidence it cites. A rate cannot
  fall below zero, and the rule-based verifier is expected to pass essentially
  every draft. An offline null on RQ4 says nothing about an LLM verifier.
* **Abstention has 6 questions.** One question moves abstention accuracy by 17
  points. Any offline movement there comes from the evidence controller (DD-052),
  not the verifier. It can be attributed to the controller only by Phase 6's
  controller-OFF arm, not by this run.
* **RQ3's subset is 15 questions.** A CI on 15 paired binary differences is
  wide; a real effect of a few questions may not be detectable.
* The generator is the scripted extractive backend throughout. It answers from
  the single best-matching block, so decomposition can change which blocks it
  sees but cannot make it combine two hops into one answer.

### Reason

A metric chosen after the result is not a test of the result. The floors are
written down now so that a null is read as what the offline stack can and
cannot show, not explained after the fact.

---

# DD-057 — The Seven Ablations Are Section 24's Six Components on the Agentic System, Plus the Existing Reranker-OFF Arm on Baseline B

**Status:** Accepted — reconciles EXPERIMENT_PLAN.md section 2 with EVALUATION_PROTOCOL.md section 24

### Decision

The Phase 6 exit criterion names "the seven ablations in
`EVALUATION_PROTOCOL.md` section 24". Section 24 lists six components, and
section 26.2 says "seven or more arms". The specifications name no seventh
component anywhere, so none is invented to reach the number. The seven are
seven *arms*, meaning measured configurations:

| # | Arm | Removed from | Reference | Directory |
| --- | --- | --- | --- | --- |
| 1 | Agent planner OFF | agentic | `results/agentic/` | `results/ablations/planner_off/` |
| 2 | Hybrid retrieval OFF | agentic | `results/agentic/` | `results/ablations/hybrid_off/` |
| 3 | Reranker OFF | agentic | `results/agentic/` | `results/ablations/reranker_off_agentic/` |
| 4 | Retrieval refinement OFF | agentic | `results/agentic/` | `results/ablations/refinement_off/` |
| 5 | Evidence controller OFF | agentic | `results/agentic/` | `results/ablations/evidence_controller_off/` |
| 6 | Verification OFF | agentic | `results/agentic/` | `results/ablations/verification_off/` |
| 7 | Reranker OFF | Baseline B | `results/hybrid/` | `results/ablations/reranker_off/` (Phase 4, exists) |

Section 24 says "each major component should be removed independently". That
means removing it from the full system, and arms 1-6 do exactly that.

Arm 3 is needed even though arm 7 exists:
* Arm 7 removes the reranker from Baseline B, where it answers RQ2 (DD-048).
* Arm 3 asks whether the reranker still earns its place once the planner merges
  several reranked rankings by RRF.

Arm 7 is kept and counted for two reasons. It is a measured configuration under
`results/ablations/`, and the reranker verdict uses both arms.

Not counted as ablations:

* **Agent loop OFF** (all four switches off). DD-050 and
  `test_all_four_off_is_baseline_b` make it Baseline B, record for record. It is
  a baseline, and Phase 5 already compared against it.
* **Hybrid OFF at the baseline level.** That is Baseline A against
  `reranker_off`, which is RQ1's comparison (STATUS.md section 9.2). It is not a
  new arm.
* **`--max-iterations 1`.** With the rule controller it behaves exactly like
  refinement OFF. `can_retrieve_again` is false in both, so the controller
  answers or abstains the same way, and only `stop_reason` differs. It belongs to
  open question 3's sweep (DD-058), not to the ablations.
* **The threshold sweep.** It tunes a value on `--split dev` and removes
  nothing.

### Reason

A count that does not match its source list is a documentation defect. There
are two ways to fix it: add a component, or read "seven" as arms.

Adding a component would mean inventing an experiment to satisfy a number,
which is the opposite of pre-declaration. Every arm above maps to a switch the
code already has, and six of them map to a line of section 24.

### Consequence

`--no-hybrid` is added to the CLI. It sets `retrieval.retrievers = ("dense",)`
and nothing else. `tests/test_ablations.py` checks that every arm differs from
the reference in exactly one configuration field.

In the agentic system, hybrid OFF still reranks the dense top 20. It is
therefore not Baseline A.

---

# DD-058 — Phase 6's Metrics, Floors, Threshold Rule and "Earned Its Cost" Rule Were Named Before Any Run

**Status:** Accepted — declared before any Phase 6 result existed. Recorded in
`statistics.PRIMARY_METRICS` under the `ablation:*` and `threshold_selection`
keys.

### Ablation arms

Each arm runs over all 76 questions, the same set as `results/agentic/`.

Each arm is compared with `compare-runs` against the full agentic system,
`results/agentic/`, as **arm − reference**. The one exception is arm 7, whose
reference remains Baseline B (DD-048).

A component **helps** on a metric when removing it makes that metric
significantly worse: the 95% CI of arm − reference excludes zero in the
harmful direction.

| Arm | Metrics the component should plausibly move (n) | Why |
| --- | --- | --- |
| planner OFF | Full-Recall@5, multi-hop + comparison (15); accuracy, multi-hop + comparison (15) | decomposition exists to retrieve each hop |
| hybrid OFF | Recall@5 (70); MRR@10 (70) | BM25 adds candidates the dense retriever misses |
| reranker OFF (agentic) | MRR@10 (70); accuracy (all) (76) | it reorders the pool; accuracy is RQ2's answer metric |
| refinement OFF | over-abstention rate (70); Full-Recall@5 (70) | a second round should turn a refusal into an answer from new evidence |
| evidence controller OFF | abstention accuracy (6); over-abstention rate (70) | the only component that refuses before generation |
| verification OFF | unsupported-answer rate (76); faithfulness (76) | RQ4 |
| reranker OFF (Baseline B, exists) | accuracy (all); faithfulness (DD-048) | unchanged from Phase 4 |

**Regression attribution.** Phase 5's two significant regressions against
Baseline B were in faithfulness and citation any-correct. Both metrics are read
on every arm against the reference.

The hypothesis, stated now: **only the evidence-controller-OFF arm**
significantly improves both, because the controller's refusals caused them
(STATUS.md section 9.3). If no arm separates the cause, or more than one does,
that is recorded as a follow-up. No unplanned run is added to settle it.

**Cost** is read on every arm:
* mean latency, as a paired contrast;
* mean generation-model calls, also paired. `model_calls_mean` is added to
  `statistics.METRICS` so it gets a paired contrast;
* reranker passes (retrieval queries issued), reported descriptively.

### "Earned its cost", per component

Three things are read for each component:

1. **Benefit:** removing it significantly worsens at least one of its own
   metrics above.
2. **Harm:** removing it significantly *improves* any of the four keep-or-drop
   metrics: accuracy (all), faithfulness, citation any-correct, abstention
   accuracy. A harm means the component causes a regression.
3. **Cost:** the paired latency and model-call differences, reported whatever
   their size.

The verdict follows from them:

* **Earned its cost:** benefit, and no harm.
* **Did not earn its cost:** no benefit. A null buys nothing, so even a
  negligible cost is unjustified (BENCHMARK_SPEC.md section 18). If the arm's
  answers are identical to the reference's, the component is called **inert on
  this stack**.
* **Not shown (trade-off):** benefit and harm both. It is reported as the
  trade-off it is, not as earned.

Offline, cost cannot disqualify a component that shows benefit. Every agent is a
rule, makes zero model calls and adds milliseconds. So the cost column is
reported but is not decisive. It does not transfer to an LLM agent, which would
add a model call per decision on a T4.

For **hybrid retrieval** and **the reranker**, the agentic arm is section 24's
test and decides the verdict. The Phase 4 baseline-level contrasts (RQ1, RQ2)
are reported beside it, and any disagreement between the two is stated.

A significant result on a metric *not* declared above is a hypothesis, not a
benefit (EVALUATION_PROTOCOL.md 26.2).

### Evidence-controller threshold (DD-052's 0.5)

* **Values:** `agents.sufficiency_threshold` ∈ {0.2, 0.3, 0.4, 0.5, 0.6}, on
  `--split dev` only (33 questions). Every other field is the reference
  configuration.
* **Selection rule:** the highest dev accuracy (all). Ties are broken in order:
  1. higher dev citation any-correct;
  2. lower dev over-abstention rate;
  3. the value nearest 0.5, the untuned default, so nothing changes without
     evidence;
  4. if two values are equally near 0.5, the higher, because it abstains more.

  Accuracy (all) is the criterion because DD-029 counts unanswerable questions
  in it. It therefore penalises both over-abstention and false answers.
* **Order of work:** the dev results are committed, and the chosen value
  recorded in a DD, before the eval run.
* **The eval run:** the chosen value is run **once** on `--split eval`
  (43 questions), into `results/experiments/threshold/eval_<value>/`. It is
  compared, on the eval split, against the reference and against Baseline B.
  Both are restricted to eval from their stored all-question runs
  (`compare-runs --split eval`).
* **Keep-or-drop:** the rule is applied to the tuned arm against Baseline B,
  exactly as DD-056 applied it to the reference.
* If the rule selects 0.5, the eval run is still made once, and the report says
  that tuning did not move the default.

### `MAX_RETRIEVAL_ITERATIONS` (open question 3)

* **Values:** `--max-iterations` ∈ {1, 2, 3}, on `--split dev`, at the reference
  threshold of 0.5. That keeps this sweep independent of the threshold choice.
* **Descriptive only.** Reported per value: questions refined, answers changed
  by the extra round(s), mean iterations, accuracy and over-abstention.
* The cap stays at 2 in every reported system. No second tuned value goes to
  the eval set, so eval is looked at for one tuned parameter only.

### Final table

The headline table (EVALUATION_PROTOCOL.md 28) is on the **eval split**,
43 questions. It has four rows: dense, hybrid, agentic and the tuned arm, each
figure with a 95% CI. Section 5.2 forbids headline results from anything else.

The stored all-question runs are restricted to eval by filtering their records,
not by re-running them. The stack is deterministic, so a re-run would be another
look at eval that adds no information.

Two other tables are kept separate from the headline:
* an all-76-question table, labelled, for continuity with STATUS.md sections
  9.2-9.3;
* the dev sweep numbers, in their own table only.

Peak VRAM is `null` offline, and is written as null, never as 0.

### Floors, stated in advance

* **Offline stack throughout:** hashing embedder, scripted extractive generator,
  term-overlap reranker, and rule-based planner, controller and verifier. No
  finding is about Qwen3-4B, bge-m3 or bge-reranker-v2-m3.
* **Unanswerable questions:** 6 of 76, 3 in each split. One question moves
  abstention accuracy by 17 points over all questions, and by 33 over one
  split. The controller-OFF arm's abstention CI will almost certainly include
  zero.
* **Multi-hop + comparison:** 15 of 76, 6 dev and 9 eval. The planner's metrics
  are bounded by this. The scripted generator also answers from a single block,
  so it cannot combine hops (DD-056).
* **Unsupported-answer rate is already 0.000** in every system. Removing the
  verifier cannot show it lowering that rate, so the verifier's primary metric
  is expected to be null by construction.
* **Refinement ran on 4 of 76 questions** in Phase 5 (DD-053). Refinement OFF can
  change at most those 4 records. That is far too few for a CI over 70 questions
  to exclude zero unless all four move.
* **Model calls:** rule agents make none. Arms differ in model calls only
  through refusals (fewer generator calls) and regenerations (more).
* **Latency** is milliseconds on a stack that loads no weights. A paired latency
  contrast is a real measurement of the stand-ins and nothing more.

### Multiple comparisons

* **Planned Phase 6 comparisons:** 6 arm files plus 2 eval files, at 21
  contrasts each, **168** in total.
* **Pre-declared among them:**
  * 23 distinct ablation contrasts: 12 per-arm and 12 attribution, with the
    verifier's faithfulness counted in both lists;
  * 4 keep-or-drop contrasts for the tuned arm against Baseline B.
* **Earlier phases:** the 97 comparisons of Phases 4-5 are reported beside
  these in the write-up.
* **Not added:** eval-split pairwise contrasts among dense, hybrid and agentic.
  Those comparisons were already made over all questions.

### Disclosure

Phase 5's diagnosis, which named the 0.5 threshold as the suspect, read failures
from both splits. The two lost answers it cited, q065 and q069, are eval
questions. So the decision *to tune this threshold* was informed by eval-set
failures, even though the *value* is chosen on dev alone. Under section 5.2 this
is a disclosed leak, and the write-up repeats it.

---

# DD-059 — The Sufficiency Threshold Is 0.3, Chosen on Dev by DD-058's Rule; the Iteration Cap Stays 2

**Status:** Accepted. Recorded and committed before the eval run.

### Dev sweep (`--split dev`, 33 questions; offline stand-in stack)

`results/experiments/threshold/dev_<value>/`. Every other field is the reference
configuration. These are dev-set numbers only (EVALUATION_PROTOCOL.md 5.2), and
they must never share a table with eval results.

| threshold | accuracy (all) | citation any-correct | over-abstention | abstention acc. (n=3) | faithfulness | controller refusals |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.2 | 0.212 | 0.567 | 0.100 | 0.333 | 0.879 | 4 |
| **0.3** | **0.242** | **0.533** | **0.133** | 0.667 | 0.818 | 6 |
| 0.4 | 0.242 | 0.533 | 0.167 | 0.667 | 0.788 | 7 |
| 0.5 (reference) | 0.242 | 0.533 | 0.167 | 0.667 | 0.788 | 7 |
| 0.6 | 0.242 | 0.467 | 0.233 | 0.667 | 0.727 | 9 |

The rule, applied mechanically:

1. **Accuracy (all):** 0.3, 0.4, 0.5 and 0.6 tie at 0.242.
2. **Citation any-correct:** among those four, 0.3, 0.4 and 0.5 tie at 0.533.
   0.6 drops out.
3. **Over-abstention:** 0.3 has the lowest of the three, 0.133 against 0.167.

**Chosen: 0.3.**

On 33 questions, the decisive difference is one answerable question that is
no longer refused. That is a tuning choice, not a finding. Its only test is
the single eval run that follows.

What the dev sweep does show is that the threshold trades coverage against
refusals monotonically:
* Controller refusals rise from 4 to 9 across the grid.
* Over-abstention and faithfulness move with them.
* At 0.2, the controller stops refusing an unanswerable question and dev
  accuracy falls.

### `MAX_RETRIEVAL_ITERATIONS` (open question 3), dev, threshold 0.5

`results/experiments/max_iterations/dev_<n>/`

| cap | accuracy (all) | over-abstention | mean iterations | questions refined | answers changed by refinement |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.242 | 0.200 | 1.000 | 0 | 0 |
| 2 | 0.242 | 0.167 | 1.030 | 1 | 0 |
| 3 | 0.242 | 0.167 | 1.030 | 1 | 0 |

* **Cap 3 is identical to cap 2.** No dev question reaches a third round,
  because the rule refiner runs out of new queries first (`no_new_query`).
* **Cap 2 differs from cap 1 on one question.** The second round turned a
  refusal into an answer. The answer is still wrong, so accuracy does not move.
* `refinement_changed_answer` is 0. That field compares drafts, and at cap 1
  this question produced no draft, only a refusal.

**Closed for the offline stack:** the cap is inert above 2, and iteration 2
changes one refusal in 33 into a (wrong) answer. As DD-058 declared, the cap
stays at 2. The question stays open for an LLM controller and refiner, which
could keep issuing new queries.

---

# DD-060 — Phase 6 Verdicts: No Component Earned Its Cost Offline, and the Controller's Refusals Are Two Rules, One of Them Fed by a Chunking Defect

**Status:** Accepted — Phase 6 findings, all from the offline stand-in stack

### Decision

DD-058's rule is applied mechanically by `src/evaluation/report.py`
(`python -m src.cli final-table`, which writes `results/final/`). Each verdict
comes from that component's agentic arm.

| Component | Its declared metrics, arm − reference | Verdict |
| --- | --- | --- |
| hybrid retrieval | Recall@5 0.000 [−0.043, +0.043]; MRR@10 +0.003 [−0.010, +0.016] | did not earn its cost |
| reranker | MRR@10 −0.011 [−0.067, +0.039]; accuracy +0.013 [0.000, +0.039] | did not earn its cost |
| planner | Full-Recall@5 (multi) +0.067 [0.000, +0.200]; accuracy (multi) 0.000 | did not earn its cost |
| refinement | over-abstention +0.014 [0.000, +0.043]; Full-Recall@5 0.000 | did not earn its cost |
| evidence controller | abstention acc. −0.167 [−0.500, 0.000]; over-abstention −0.100 [−0.172, −0.029] | did not earn its cost; **removing it improves faithfulness and citation** |
| verifier | unsupported rate 0.000 (floor); faithfulness +0.026 [0.000, +0.066] | did not earn its cost |

Phase 4's baseline-level contrasts disagree with the agentic arms in one
place:
* **Hybrid retrieval.** Without the agent loop, hybrid retrieval significantly
  improves ranking over dense: MRR@10 +0.074, and Full-Recall@5 is also
  significant. Those were RQ1 *secondaries*, and its primary, Recall@5, was
  n.s. Inside the agentic system, even the ranking gain disappears. The
  planner's RRF merge over sub-queries evidently re-ranks as much as the
  retriever pair does.
* **Reranker.** Both levels agree: no answer gain.

### Findings recorded with the verdicts

1. **Pre-declared attribution confirmed.** Only controller OFF significantly
   improves both faithfulness (+0.105 [+0.039, +0.171]) and citation
   any-correct (+0.086 [+0.029, +0.157]). No other arm moves either one. Phase
   5's regression is the controller's.
2. **The controller has two refusal rules, and the threshold governs only one
   of them.** Of its 13 refusals in `results/agentic/`:
   * 8 are coverage-only;
   * 2 are number-only (q005, q069);
   * 3 fail both.

   The eval run at threshold 0.3 still refuses 6 eval questions, 3 of them
   number-only. No threshold can release those. This is why tuning 0.5 → 0.3
   changed no eval answer.
3. **The structure chunker hides heading text from every component that
   decides.** `doc1.pdf` has two pages, and both begin with "GATE 2027 IIT
   Madras | Organizing Institute". Parsing keeps the line: the page text
   contains it, and running-header removal does not fire on a 2-page document
   (`header_footer_min_pages = 3`). The structure chunker then takes the line as
   a heading and stores it in `chunk.section` instead of `chunk.text`. `section`
   is used only to label citations. The embedder, BM25, reranker, generator,
   controller and verifier all read `chunk.text`, so none of them ever sees the
   line. The consequences:
   * q001's answer ("IIT Madras") is unrecoverable by every system;
   * "2027" is missing from every GATE chunk, which triggers the number rule
     on q001, q002 and q005.

   This is a chunking defect, upstream of every system measured. It is recorded
   rather than fixed here, because fixing it would change every stored
   baseline.

   *Correction, made before this branch was merged:* the first draft of this
   DD blamed running-header removal. Tracing the line through
   `PdfParser` and the chunker showed it is the heading-to-`section` move.
4. **q065, the first `verification` record, is a marker-parsing defect, not a
   verifier-threshold problem.** The draft is the correct passage, copied
   verbatim from block [C1]. That passage contains the paper's own
   bibliography reference "shrinking[3]". `citations.py` accepts a bare `[3]`
   as a marker, so the reference became `[C3]`. The verifier then checked the
   preceding claims against block C3, a licence notice, found term support of
   0.07-0.17 and missing numbers, and rejected a correct answer.
5. **Open question 3 is closed for the offline stack** (DD-059). A cap of 3
   is identical to a cap of 2, and a second round changes one refusal in 33
   dev questions into a (wrong) answer.

### Multiple comparisons

Phase 6 made 8 comparison files of 21 contrasts each, **168 contrasts**:

| Source | Contrasts | Significant |
| --- | ---: | ---: |
| 6 ablation arms | 126 | 5 |
| 2 eval files for the tuned arm | 42 | 5 |

The significant ablation contrasts are:
* 4 in the controller arm: faithfulness, citation, over-abstention and model
  calls;
* 1 isolated nDCG@10 result in the planner arm. It is undeclared, so it is
  treated as a hypothesis.

The significant eval contrasts are:
* the latency difference in both files, measured across sessions and not a
  finding;
* faithfulness, citation and over-abstention against Baseline B, which
  replicate Phase 5 on the eval split.

With Phases 4-5, the project has made **265** paired contrasts.

### Reason

EVALUATION_PROTOCOL.md 26.3: a null is a finding. Every component's null here
is bounded by the floors DD-058 stated in advance, so these verdicts are about
the rule-based and hashing stand-ins. They are not verdicts on the components
as designed for the model stack.

---

# DD-061 — Every Chunk Carries Its Section Heading, and No Table Is Cut Off

**Status:** Accepted — changes what every system sees; every stored offline
result is regenerated under it (DD-069). Issue #13.

### Decision

The structure chunker now guarantees that every line a page shows reaches
`chunk.text`. Two changes do this:

1. **Headings.**
   * Every chunk starts with its section heading, not only the chunk the
     heading opened.
   * When a heading is followed only by tables, as on `doc1.pdf`, the headings
     waiting in the buffer lead the first table instead of being dropped at
     the end of the document.
   * A heading still waiting when the document ends becomes its own chunk.
   * `chunk.section` is unchanged and still labels citations.
   * The repeated heading counts toward `chunk_size` (DD-030): the room left
     for content is `chunk_size − len(heading) − 2`, never less than half the
     chunk size.
2. **Tables.**
   * A table over `max_table_chars` is split into row groups, each repeating
     the header rows (every line up to the `| --- |` rule).
   * It is no longer cut off with "[table truncated]".
   * A single row longer than the cap is kept whole.

The repeated heading is a label, not evidence. It adds no page to the chunk's
`pages`, so a chunk on page 4 under a heading from page 3 still cites page 4.

The fixed-size chunker is untouched and records no section (DD-032), so the
DD-009 comparison still sets structure against no structure.

### Reason

`chunk.section` is read only by citation labels. The embedder, BM25, the
reranker, the generator, the evidence controller and the verifier all read
`chunk.text`. DD-060 traced q001, q002 and q005 to this.

On `doc1.pdf`, "GATE 2027 IIT Madras | Organizing Institute" is followed only
by tables. Before the fix:
* it sat in the heading buffer;
* it labelled the tables' `section`;
* the final `flush()` discarded it.

So "2027" and "IIT Madras" were invisible to every component.

The invariant written for this fix exposed a second loss, which no DD had
recorded. Three `doc2.pdf` tables exceed 4,000 characters and lost 20 lines to
truncation.

### Test

`tests/test_chunking.py::TestNoPageTextIsLost` asserts that every non-blank
line of every page of the five benchmark PDFs appears in at least one chunk.
Whitespace is compared collapsed, because segmentation joins a paragraph's
lines with spaces.
* Before the fix, it failed on `doc1.pdf` (the title line, twice) and
  `doc2.pdf` (20 table lines).
* After the fix, it passes on all five.

Unit tests cover:
* a heading followed only by tables;
* a long section whose every chunk carries the heading within `chunk_size`;
* a 200-row table split with its header.

### Trade-off

* Repeating a heading costs up to about 120 characters of each chunk's 1,200.
* Retrieval now scores the heading once per chunk under it, which can tilt BM25
  towards heading terms. This is measured, not assumed, by the regenerated
  results.

### Consequence

Chunk text changes on every benchmark document. Every result in `results/` was
measured under the old chunker and is regenerated under DD-069.

---

# DD-062 — A Bare `[n]` Is a Citation Only If the Evidence Does Not Already Contain It

**Status:** Accepted. Issue #14.

### Decision

**The resolver.** `resolve_citations` still accepts a bare `[n]`, because
small models drop the `C` prefix. It now treats one as source text when that
exact bracketed token already occurs in the evidence text. It leaves such a
token in place and cites nothing.

**Unchanged:**
* A prefixed `[C3]`, which never occurs in source text, is always a marker.
* A bare `[1]` that the evidence does not contain still resolves to block 1.

**The readers.** Two readers of a *resolved* answer now count only the
canonical `[Cn]` form the resolver emits:
* the verifier's `cited_numbers` (`src/agents/text.py`);
* citation completeness (`src/evaluation/metrics.py`).

Leaving the bare token in the answer is not enough on its own. Both readers
used the resolver's old permissive pattern, so the verifier would still have
read "shrinking[3]" as a citation of block 3.

**Scope limit.** Stripping markers before counting terms or numbers
(`content_terms`, `numbers_in`, `content_tokens`) is unchanged.

**Version.** `SCORING_RULES_VERSION` → `2026-09-24.1`.
* It is declared score-compatible with `2026-09-23.2`. Before this change the
  resolver rewrote or removed every bare group, so no stored answer contains
  one, and completeness scores every stored record as before. A test checks
  this claim against every stored `per_question.json`.
* `scores_comparable` now accepts any two versions that are each
  score-compatible with the current one, because they all score identically.

### Reason

DD-060 finding 4 is q065. The verifier rejected a correct draft that was a
verbatim passage from block C1:
1. The passage carries the paper's own reference, "shrinking[3]".
2. The resolver rewrote that reference to `[C3]`.
3. The verifier checked the claim against block C3, a licence notice, and
   failed it.

### Alternative rejected

Stop accepting a bare `[n]` altogether. That breaks citation for any model
that drops the prefix, which small models do. The evidence-text test separates
the two cases directly.

### Limitation

A bare `[n]` that the model meant as a citation, and that also happens to
occur verbatim in the evidence, is now left uncited. Quoting is the far more
likely reading of such a token.

---

# DD-063 — The Evidence Controller's Number Rule: Decided on Dev, by a Rule Written First

**Status:** Rule declared 2026-09-24, before any run under DD-061 and DD-062.
The outcome is appended below it. Issue #15.

### Background

The rule-based evidence controller refuses unless every number in the question
appears in the context (DD-052). In Phase 6, 5 of its 13 refusals involved this
rule. Three of the five (q001, q002, q005) trace to the DD-061 chunking defect,
because "2027" never reached the context. The GPU run uses the LLM controller,
which does not have this rule, so a change affects the offline stack only.

### Rule, declared before looking

1. **Run.** `python -m src.cli run-benchmark --system agentic --offline --split
   dev` on the DD-061 and DD-062 code, at the default threshold 0.5, into a
   scratch directory. Eval is not run and not read for this decision.
2. **Count.** A refusal is *number-only* when all of the following hold:
   * `abstention_source` is `evidence_controller`;
   * the question is answerable;
   * the final round's `evidence_decision` has a non-empty `missing_numbers`;
   * every query's coverage is at or above the threshold.
3. **Decide.**
   * **0 number-only refusals:** no change. The rule is recorded and kept.
   * **1 or more:** make exactly one change: numbers of a single digit (0-9)
     are exempt from the rule. Years, quantities and multi-digit identifiers
     stay checked. Then re-run dev and record the before-and-after counts. No
     second change is tried.

### Disclosure

The candidate change was chosen with q069 ("iPhone 6") in mind, and q069 is an
eval question. DD-060 already inspected it. Choosing the candidate is therefore
informed by one eval failure. Applying the candidate is decided by dev counts
alone.

### Outcome (appended after the dev run)

**Offline stand-in stack, `--split dev` (33 questions), threshold 0.5.**

| Controller refusals on dev | Phase 6 reference | Under DD-061 and DD-062 |
| --- | ---: | ---: |
| total | 7 | 5 |
| number-only, answerable | 0 | **0** |
| both rules (number and coverage) | 2 (q001 answerable, q007 unanswerable), both missing "2027" | 0 |
| coverage-only | 5 (q051, q053, q055, q057, q061) | 5 (the same) |

**Decision: no change.** No number-only refusal of an answerable dev question
remains, so the declared rule keeps the number rule as it is.

What moved:
* **"2027" now reaches the context.** Neither q001 nor q007 trips the number
  rule any more.
* **q007 is no longer refused.** It is an unanswerable dev question that the
  reference refused only because "2027" was missing. That was a right refusal
  for a wrong reason, and it is gone. It is reported here rather than hidden,
  because it will show up in the regenerated abstention numbers (DD-069).

The number-only refusals DD-060 listed, q005 and q069, are eval questions. They
were neither counted nor looked at for this decision.

---

# DD-064 — Resumable Benchmark Runs, Refused Across Configurations

**Status:** Accepted. Issue #16.

### Decision

**The checkpoint now runs from the command line.** `run_benchmark_cli` passes
its output directory to `run_benchmark` as `checkpoint_dir`, so
`per_question.json` is rewritten after every question. Before this, only a
caller that passed `out_dir` got checkpoints, and the CLI did not pass it.
`EXPERIMENT_PLAN.md` section 4's "checkpoint per-question results" was
therefore true of the library but not of the command people actually run. The
other three files are still written once, at the end.

**`run-benchmark --resume`** works as follows:
1. It loads the records already in `--out`.
2. It refuses to start if any record's `config_fingerprint` differs from the
   current configuration's, or if a record answers a question outside the
   current `--questions` / `--split` / `--limit` selection.
3. A record whose run raised (`system-runtime`) is dropped, so its question is
   asked again. A crash is usually the session that died, not the question.
4. Kept records stay in the position their question takes in a normal run.
   Their scores are rebuilt with `QuestionScore.from_record`.
5. A document whose questions are all done is not indexed again.
6. The four files are written as for any run.

`--resume` with `--judge` is refused, because the judge's summary would cover
only this session's questions. With nothing stored, `--resume` is a fresh run.

### Guarantee and its test

`tests/test_resume.py` interrupts an offline agentic run after 9 of 10
questions and resumes it. That leaves one document finished and one half done.
The resumed `per_question.json` equals an uninterrupted run's record for
record, excluding the timing fields (`latency`, `*_s`).

Headline means agree to 1e-4. Kept records carry their stored scores, rounded
to 4 decimal places as written. That is the same view the confidence intervals
and `compare-runs` already read.

A changed chunk size is refused, and so is an out-of-selection record.

### Limitation

In a resumed run's `results.json`, two figures cover only the resumed session:
* `index_seconds_total`;
* `documents_indexed`.

The summary says so with `resumed_records`, which appears only in a resumed
run. The records' own timings are kept as they were measured.

### Consequence

The fingerprint hashes every configuration field (`RAGConfig.fingerprint`), so
a resume across code that added a field is refused too. That is the right
default for a run meant to be one experiment.

---

# DD-065 — Follow-Up Questions: A Rewriting Layer Above the Pipeline

**Status:** Accepted. Issue #17.

### Decision

`src/chat/session.py` adds `ChatSession(pipeline, rewriter=None, max_turns=5)`:

1. It keeps the last `max_turns` turns: question, standalone question, answer.
2. Before calling `pipeline.ask`, it rewrites the new question into a
   standalone one. The pipeline sees only that standalone question, never the
   history.
3. It records `metadata["conversation"]` on the result. The record holds:
   * the turn number;
   * the original and standalone questions;
   * whether the question was rewritten;
   * which rewriter ran;
   * whether it fell back;
   * the rewriter's model calls.

Two rewriters, chosen by `build_rewriter` from what the pipeline has loaded:

* **`LLMRewriter`** asks the pipeline's own generation backend, through the new
  read-only `pipeline.backend` property. No second model is loaded
  (ARCHITECTURE.md section 21).
  * A reply that is empty, the refusal sentence, or more than
    `3 × len(question) + 200` characters is unusable. The rules then answer,
    and the rewrite is marked `fallback`, in the spirit of DD-055.
  * The first turn makes no model call.
* **`RuleBasedRewriter`**, offline. A question is a follow-up when it:
  * contains a referring word ("it", "that", "those", ...);
  * opens with a continuation ("and", "what about", ...);
  * or has fewer than three content terms.

  A follow-up becomes `"<question> (<previous standalone question>)"`.

### Why above the pipeline

The benchmark measures one self-contained question at a time, and the stored
results depend on that. A layer that only calls `pipeline.ask` cannot change
what a single question retrieves or how it is answered:
* the first turn of a chat is passed through unchanged;
* the harness never constructs a `ChatSession`.

`tests/test_architecture.py::TestChatLayer` asserts that ingestion, chunking,
retrieval, reranking, generation, agents, evaluation, benchmark and
`pipeline.py` never import `src/chat`. `tests/test_chat.py` checks that a first
turn equals a bare `pipeline.ask`.

### Alternatives rejected

* **Passing the history into the prompt.** It changes the generator's input for
  every question, so single-turn answers would no longer be the benchmarked
  ones.
* **A second, small rewriting model.** ARCHITECTURE.md section 21 forbids
  loading several generation models, and a T4 has no room for one.

### Limitation

The rule rewriter is crude:
* it cannot resolve "the second one";
* it treats a short standalone question ("What is RAG?") as a follow-up.

Appending the previous question only widens retrieval, so the cost is a
noisier query, not a wrong answer. It exists so the chat runs and is tested
offline. It is not a measured component: no benchmark question is multi-turn,
so no follow-up rewrite has a number attached, on either stack.

---

# DD-066 — The Chat Interface: Gradio, Imported Lazily, Over Plain Functions

**Status:** Accepted. Issue #18.

### Decision

`src/chat/ui.py` builds the notebook's chat app as a Gradio `Blocks`. The app
lets the user:
* upload one or more PDFs;
* choose dense, hybrid or agentic;
* press **Index**;
* chat.

Each answer shows its page citations, and the source file when more than one
PDF is loaded. A refusal is shown as **Refused:** followed by the canonical
sentence. A collapsible "Agent trace" panel shows:
* the follow-up rewrite, if any (DD-065);
* the question type and sub-queries;
* each round's queries and evidence-controller verdict;
* the stop reason, the verifier status, and who refused.

The behaviour lives in plain functions over a `ChatState`: `load_documents`,
`respond`, `format_answer`, `format_trace`, `format_error` and `format_status`.
`build_app` only wires them to components, and it is the one place gradio is
imported. `tests/test_architecture.py` checks that.

`tests/test_chat.py` covers indexing, multiple PDFs, errors, answering, traces
and refusals without gradio. One test builds the real app, and it is skipped
when gradio is absent.

**Multiple PDFs.** A new `index_documents(paths, on_error=None)` on the
pipeline parses and chunks every file into one index. Chunk ids carry the
document id, so they cannot collide. `index` is untouched, so the benchmark
still indexes one document at a time.

**Errors.** A file that fails to parse (encrypted, corrupt, image-only without
OCR) is reported by name with its whole message, which already carries its
remedy (`src/errors.py`), and skipped. The remaining files are still indexed.

**Status table.** After indexing, the status table shows pages, chunks and
OCR'd pages per file. Offline mode says "offline stand-in stack" in the table.

**Dependencies.** `requirements-colab.txt` is `-r requirements-models.txt` plus
gradio (`>=5,<7`) and pytesseract. The Tesseract binary is a system package the
notebook installs with `apt-get`.
* gradio, pytesseract and Tesseract are all Apache-2.0. They are recorded like
  every other licence: a trailing comment in the requirements file, a NOTICE
  table and README section 20.
* A new architecture test requires every requirement line to carry a licence
  comment and to appear in NOTICE.

### Reason

The brief asks for a chatbot, and Gradio is the standard way to serve one from
Colab: `launch(share=True)` gives a public link with no server to run. Keeping
the logic outside the library means the suite does not need a web framework,
and the interface cannot drift from what is tested.

### Limitation

Gradio's own dependency tree was not audited licence by licence. It is an
optional, Colab-only extra and is never imported by the library outside
`ui.py`. NOTICE says so.

### Addition (2026-10-11): `python -m src.cli chat`

The app could only be started from notebook section 10. The `chat` command now
serves the same `build_app()` on its own. Its flags:
* `--system` sets the system the page opens with, `agentic` by default.
* `--offline` uses the stand-in stack.
* `--share` adds the public link; `--host` and `--port` set the address.

The command adds no logic beyond the app, and it takes no ablation flags. It
fails with a one-line remedy, not a traceback, in three cases:
* Gradio is missing;
* the model stack is asked for with no CUDA device;
* the port is busy.

It still imports Gradio only through `ui.py`, so the licence rule above holds.

Verified on this machine with `--offline` over HTTP (`gradio_client`): two
PDFs were uploaded and indexed, a question got a cited answer naming its file,
a follow-up was rewritten, and an unanswerable question was refused.
Permanent hosting is still out of scope (PROJECT_SPEC section 11). Issue #29.

---

# DD-067 — OCR Is On by Default, for Pages With No Text Layer Only

**Status:** Accepted. Issue #19.

### Decision

The brief says "any uploaded PDF", and scanned PDFs are PDFs. So OCR is a core
feature, not an option.

**Configuration.** `IngestionConfig` gains three fields:

| Field | Default |
| --- | --- |
| `ocr` | `True` |
| `ocr_languages` | `"eng"` |
| `ocr_resolution` | 300 DPI |

Every preset, `offline()` included, inherits `ocr=True`, and a test checks all
three presets. `describe()` records `ocr`, so it appears in every run's
`config.json`. The CLI's `--no-ocr` turns it off, for speed or to reproduce
the old refusal.

**Which pages.**
* A page is OCR'd when its extracted text is empty and it carries at least one
  image. That covers fully scanned PDFs and the scanned pages of an otherwise
  digital one.
* Pages with a text layer are never OCR'd, however short that layer is.

**How.**
* The page is rendered with the existing pdfplumber → pypdfium2 path
  (`render_page_images` in `src/ingestion/render.py`). There is no PyMuPDF,
  which is AGPL and test-only (DD-033).
* The image is read by `TesseractOcr` (`src/ingestion/ocr.py`, pytesseract over
  the Tesseract binary).
* The recognised text goes through the same character normalization and
  hyphen joining as extracted text. It is split into paragraph blocks with no
  font size, so the chunker treats it as body text.

**Recording.**
* An OCR'd page records `metadata["ocr"] = True` and the engine's name.
* The document records `ocr_pages`.
* A chunk drawn from an OCR'd page records `ocr: True`, which is `meta_ocr` in
  records.
* The keys are added only when OCR ran, so a text PDF's pages, document and
  chunks are exactly what they were.

**Missing engine.** If a page needs OCR and pytesseract or the binary is
missing, `OCRUnavailableError` is raised. Its message gives:
* `apt-get install -y tesseract-ocr` for Colab/Debian, plus brew and Windows;
* `pip install pytesseract`;
* `--no-ocr`.

A document is never returned with the page silently empty. The check runs only
when a page needs OCR, so text PDFs never import pytesseract.

**`ScannedPDFError` stays.** It now has two messages:
* **OCR on:** OCR ran but the document is still near-empty. The message names
  the likely causes: faint, handwritten, or another language, with
  `ocr_languages`.
* **OCR off:** OCR was not tried, and the message says how to turn it on.

**Confinement.** pytesseract and pypdfium2 join the libraries
`tests/test_architecture.py` confines to `src/ingestion/`.

### Stored results are unaffected by this DD alone

`tests/test_ocr.py::TestTextPagesAreNeverOcrd` parses each of the five
benchmark PDFs twice:
* once with OCR on and an engine that fails the test if called;
* once with OCR off.

The two parses have identical pages, blocks, metadata and document metadata.
No benchmark page lacks a text layer, so OCR never runs on the benchmark.

The configuration fingerprint does change, because it hashes every field.
Results are regenerated under DD-069 regardless.

### Cost, measured offline on this machine

The rendering half of OCR at 300 DPI, 5 pages × 3 repeats, on this CPU
(Intel64 Family 6 Model 154, Python 3.13):

| Page | Median per page | Image |
| --- | ---: | --- |
| an image-only A4 page (test fixture) | 0.127 s | 2480 × 3509 px |
| a text A4 page (`doc5.pdf`), for scale | 0.221 s | 2482 × 3508 px |

**The Tesseract half was not measured here,** because this machine has no
Tesseract binary. The notebook's scanned-PDF demo prints the measured seconds
per OCR'd page on Colab. That figure, not an estimate, is what the Colab run
reports. For a text PDF the cost is zero: nothing is rendered.

### Tests

`tests/test_ocr.py` uses a fake engine, so the suite runs without Tesseract.
It covers:
* a fully scanned PDF;
* a mixed PDF, where only page 2 is OCR'd and pages 1 and 3 are identical to an
  OCR-off parse;
* chunk `meta_ocr`;
* OCR that reads nothing;
* a scanned PDF answered with page citations through the pipeline;
* missing pytesseract;
* a missing binary.

One test runs the real Tesseract on a rendered page, and it is skipped where
the binary is absent, as it is here. The old scanned-PDF tests now use
`--no-ocr` / `ocr=False`.

### Limitations

* **A page with a short text layer** (a stamped page number over a scanned
  image) is not OCR'd, because pages with a text layer never are. Such a
  document may still be refused as scanned, with the remedy in the message.
* **Text drawn as vector outlines** (no image, no text layer) is not OCR'd. It
  fails as `EmptyDocumentError`, as before.
* **OCR text has no font sizes,** so headings on scanned pages are found only by
  numbering or capitals.

---

# DD-068 — Two Notebooks, Generated by a Script, Tested by Running One

**Status:** Accepted. Issue #20.

### Decision

`notebooks/build_notebooks.py --ref <tag>` generates both notebooks with
nbformat. The default ref is `v0.7-gpu-run`. Neither is edited by hand.

**`agentic_pdf_rag.ipynb`, the deliverable** (DD-002). It follows PROJECT_SPEC
section 12's fifteen items in order, and every code cell has a markdown cell
before it. The cells cover:
1. **Setup.** It finds the checkout, or clones the pinned tag (DD-034) and
   prints the commit. In Colab it runs `apt-get install -y tesseract-ocr`
   (always, because OCR is on by default) and installs
   `requirements-colab.txt`.
2. **Mode switch.** `OFFLINE = not torch.cuda.is_available()`, announced in a
   banner. The model-stack configuration is validated here, and weights load
   on the first question.
3. **Config.** `config.describe()`.
4. **Upload.** `UPLOAD = True` for your own file. Otherwise it uses bundled
   `doc5.pdf` (CC-BY-4.0), so *Run all* is unattended.
5. **Parse, chunk and index,** with page, chunk and OCR'd-page counts and
   timings.
6. **A scanned-PDF demo.** It draws text into an image, saves an image-only PDF
   with Pillow and parses it. It prints the OCR'd page's text and seconds per
   page, or the install remedy where Tesseract is missing.
7. **Dense and agentic, side by side,** on the benchmark's own questions for
   that PDF, read from `questions.json`. Refusals are marked.
8. **The agent trace.**
9. **The chat UI.** `share=True` in Colab; built but not launched elsewhere.
10. **An optional benchmark cell,** `--limit 5` by default, into a temporary
    directory, never `results/`.
11. **Metrics and ablations,** rendered from `results/final/REPORT.md` and from
    `model_stack/results/final/REPORT.md` when present, each with its stack
    caveat.
12. **Latency, and peak VRAM,** printed as null offline.
13. **A three-turn `ChatSession` demo.**

Pipelines are built one at a time and freed in between (`del`, `gc`,
`torch.cuda.empty_cache`), so a T4 never holds two copies of the weights
(ARCHITECTURE.md section 21).

**`gpu_benchmark_run.ipynb`, the runner for the Colab T4.** In order:
1. A GPU check.
2. Drive mounted, `HF_HOME` on Drive, a clone at `REF`, Tesseract, the install.
3. `COMMIT.txt`, which asserts that HEAD is the tag.
4. A smoke test: one `ask`, then `run-benchmark --limit 3`. It prints a
   paste-back block: the answer and pages, `peak_vram_gb`,
   `llm_parse_failure_rate`, seconds per question, and an estimated full run
   (agentic latency × 859 question-runs, an upper bound).
5. One cell per run, each with `--resume` and output under
   `<Drive>/model_stack/results/`:
   * dense, hybrid, hybrid `--no-rerank`;
   * agentic and its six arms (DD-057);
   * `--max-iterations 1/2/3` on `--split dev`.
6. The Phase 4-6 `compare-runs` pairs.
7. `final-table --root <Drive>/model_stack`.
8. A zip of `model_stack/` to bring home.

**No threshold sweep, and a corrected reason.** Earlier documents said
`sufficiency_threshold` is read only by the rule controller. That is
incomplete. It also decides which queries `MissingTermsRefiner` rewrites
(`src/agents/refinement.py`). It also acts inside the LLM controller, which
always computes the rule result and falls back to it on a parse failure
(`src/agents/evidence.py`).

The sweep is still left out, as the run plan specifies. The LLM controller
makes the sufficiency decision itself. The threshold's remaining effect on the
GPU run is limited to refinement targets and to parse-failure fallbacks, and
the smoke test's parse-failure rate bounds the fallbacks. The default 0.5 is
used, unchanged.

### Tests (`tests/test_notebooks.py`)

* **Drift.** Each committed notebook equals the script's output, compared with
  line endings normalized.
* **Validity.** Both notebooks are valid nbformat 4.
* **Explained cells.** Every deliverable code cell is preceded by markdown.
* **Pinned tag.** REF is a tag, and `main`, `master` or a branch name is
  refused by the builder.
* **Imports.** Every `src.` import in either notebook exists.
* **The runner's structure.**
  * every run resumes under the model-stack root, and none writes to
    `results/`;
  * every arm and the dev sweep are present;
  * no `--sufficiency-threshold`;
  * every comparison, `final-table --root`, COMMIT.txt, `HF_HOME`, Tesseract;
  * the fields of the paste-back block.
* **No typed-in numbers.** No three-decimal number appears in the deliverable.
* **Execution.** The whole deliverable is executed with nbclient in offline
  mode, with no errors, the OFFLINE banner, and a null peak VRAM. It takes
  about 30 s on this machine, so it stays in the default suite. The CI job's
  20-minute budget has room for it. `SKIP_NOTEBOOK_EXECUTION=1` skips it, and
  it skips itself on a machine with a GPU, where it would not be testing the
  offline path.

nbformat, nbclient and ipykernel (all BSD-3-Clause) join `requirements-dev.txt`
and NOTICE. gradio and pytesseract become the `colab` extra in
`pyproject.toml`.

### Limitations

* **Colab itself is not tested here.** The Colab-only branches (the clone,
  `apt-get`, `files.upload`, `share=True`, Drive) cannot run on this machine.
  "Run all in a fresh Colab runtime" remains a manual check, in `NEXT_STEPS.md`.
* **The tag does not exist yet.** The notebooks pin `v0.7-gpu-run`. Until that
  tag is pushed, a fresh Colab clone fails at step 1 with git's "Remote branch
  not found".


### Correction (2026-09-25): the first GPU run measured the wrong code

The tag `v0.7-gpu-run` was first created on `68cdc9b`, the `main` commit
before this release was merged. The runner clones the tag by name, so the
first Colab run measured the pre-release system: none of DD-061 to DD-067.
`COMMIT.txt` and the stored scoring version (`2026-09-23.2`) show this. The run
covered dense, hybrid and hybrid without the reranker before it stopped. Its
results are kept outside the repository, as a pilot, and are not reported as
the model-stack run.

Three changes:
* **The tag was moved** to the release's merge commit. It had been used only by
  this one run.
* **The runner now asserts** that the cloned code contains
  `notebooks/gpu_benchmark_run.ipynb`, so a tag on older code fails at cell 3
  instead of running the wrong system for hours.
* **`sh()` now streams the command's output into the cell,** unbuffered, in
  both notebooks. Colab does not display a subprocess's own output, so the
  first run showed no per-question progress at all.

### Correction (2026-10-09): the chatbot notebook crashed after its own install

On a GPU runtime, *Run all* on `agentic_pdf_rag.ipynb` failed in cell 5b with
`TypeError: function takes at most 16 arguments (17 given)`, raised inside
`PIL/Image.py`. Colab imports Pillow before the notebook runs. Cell 2's
`pip install -r requirements-colab.txt` replaced it on disk, so the kernel mixed
the old compiled extension with the new Python files. The GPU runner never hit
this, because it runs everything in subprocesses. The offline test could not
catch it, because outside Colab cell 2 installs nothing (issue #25).

Two changes:
* **Cell 2 compares versions before and after the install.** It records the
  installed version of every distribution the kernel has already imported. If
  the install changes any of them, it names them and restarts the runtime once.
  The second *Run all* installs nothing and runs through.
  `tests/test_notebooks.py` executes this logic with a faked install, both with
  and without a changed package.
* **Cell 5b no longer aborts the notebook** if OCR runs but reads too little.
  It now reports the `ScannedPDFError`, and its fallback font is large enough
  to read.

The pinned tag is unchanged: neither fix touches `src/`.

---

# DD-069 — Offline Results Regenerated After DD-061 to DD-063; Threshold Re-Chosen on Dev, Eval Looked at a Second Time

**Status:** Part 1 was written and committed with the dev results, before the eval
run. Part 2, the eval outcome, is appended after it. Issue #21.

> **Offline stand-in stack throughout**, as in STATUS.md 9.1-9.4: hashing
> embedder, scripted extractive generator, term-overlap reranker and rule-based
> agents. No figure here is about Qwen3-4B, bge-m3 or bge-reranker-v2-m3.

### Why everything was regenerated

DD-061 changes chunk text on every benchmark PDF, and DD-062 changes citation
resolution. Every stored result therefore measured a system that no longer
exists. DD-063 changed no code, and DD-067's OCR provably changes nothing for
the benchmark PDFs (`tests/test_ocr.py`).

The following were re-run with the commands in the previous `NEXT_STEPS.md`
step 1e:
* `results/baseline`, `hybrid` and `agentic`;
* all seven ablation arms (DD-057);
* all eleven comparisons;
* the dev threshold sweep and the dev iteration-cap sweep.

**One arm was resumed.** `ablations/refinement_off` stopped at question 54 of
76 when Windows refused a checkpoint rewrite (fixed: result files are now
written atomically, with retries, DD-064). It was finished with
`run-benchmark --resume`, which carried over the 54 stored records under the
same configuration fingerprint. Its `results.json` records
`resumed_records: 54`.

### Part 1 — the threshold, re-chosen on dev by DD-058's rule, unchanged

`--split dev`, 33 questions, dev-only numbers:

| threshold | 0.2 | 0.3 | 0.4 | 0.5 | **0.6** |
| --- | ---: | ---: | ---: | ---: | ---: |
| accuracy (all) | 0.242 | 0.273 | 0.273 | 0.273 | **0.303** |
| citation any-correct | 0.667 | 0.633 | 0.633 | 0.633 | **0.533** |
| over-abstention | 0.067 | 0.100 | 0.133 | 0.133 | **0.233** |

**The rule chooses 0.6.** DD-058's first criterion is the highest dev accuracy
(all), and 0.6 has it alone, 0.303. No tie-break applies.

This choice is recorded as the rule makes it, not as it looks. 0.6 also has the
lowest dev citation any-correct and the highest over-abstention of the five
values. The accuracy lead is one question in 33. A rule that ranks accuracy
first chose a threshold that refuses more answerable questions. The eval run
below will show whether that holds up. Changing the rule after seeing this
table would be the tuning-on-the-result that DD-058 exists to prevent.

The previous choice, 0.3 (DD-059), was made on the pre-DD-061 system and is
superseded. The code default stays 0.5, and 0.6 exists only as the tuned arm.

**Iteration cap (descriptive, DD-058):**

| `--max-iterations` | 1 | 2 | 3 |
| --- | ---: | ---: | ---: |
| accuracy (all) | 0.273 | 0.273 | 0.273 |
| citation any-correct | 0.600 | 0.633 | 0.633 |
| over-abstention | 0.167 | 0.133 | 0.133 |

A cap of 3 is identical to 2 on these figures, and the cap stays 2, as in
DD-059.

### Disclosure (EVALUATION_PROTOCOL.md 5.2)

**Eval is about to be looked at a second time.** The first time was DD-059's
0.3 run on the old system. Two consequences follow:
* this eval run is not a clean first look;
* the DD-061 to DD-063 defects it measures were themselves found partly by
  inspecting eval failures (q065, q069 in DD-060).

The threshold value was chosen on dev alone. The eval run is made once, at 0.6,
and it is reported whatever it shows.

### Part 2 — the eval run and the regenerated verdicts (appended after the eval run)

**Eval, run once at 0.6** (`results/experiments/threshold/eval_0.6/`). The
stale `eval_0.3/` from the pre-fix system was removed rather than left beside
it. Against Baseline B on eval (43 questions):

| Metric | B | 0.6 | 0.6 − B, 95% CI | Verdict |
| --- | ---: | ---: | --- | --- |
| accuracy (all) | 0.209 | 0.140 | −0.070 [−0.163, +0.023] | n.s. |
| faithfulness | 0.953 | 0.774 | −0.179 [−0.302, −0.070] | significant regression |
| citation any-correct | 0.675 | 0.525 | −0.150 [−0.275, −0.050] | significant regression |
| over-abstention | 0.050 | 0.225 | +0.175 [+0.075, +0.300] | significant regression |
| abstention accuracy (n=3) | 0.000 | 0.333 | +0.333 [0.000, +1.000] | n.s. |

**Not kept**, by the rule DD-056 applied. Against the 0.5 reference, 0.6 also
significantly regresses faithfulness, citation and over-abstention. Dev's lead
was one question in 33. On eval the higher threshold does what its dev
citation and over-abstention figures warned: it refuses more answerable
questions. It is the first system to refuse an eval unanswerable question
(1 of 3), and that CI spans [0, 1].

**Regenerated headline (offline, all 76).** Agentic against B:
* faithfulness −0.079 [−0.145, −0.026];
* citation any-correct −0.057 [−0.114, −0.014];
* over-abstention +0.071 [+0.014, +0.129].

All three are significant regressions, and smaller than Phase 5's (−0.132,
−0.143, +0.129). Accuracy is n.s. **The agentic system is still not kept, and
no component earned its cost.** The evidence controller is still the only arm
that recovers faithfulness (+0.079) and citation (+0.057).

The fixes change two things:
* the controller's refusals fall from 13 to 9, 8 of them answerable;
* the verifier is inert. It passed all 67 answers it checked, and removing it
  changes no answer.

**What moved, by defect.**
* **q001** is correct for every system (DD-061).
* **q065** is correct, and passes verification (DD-062).
* **q002 and q005** are no longer refused, but are wrong (the generator's
  ceiling).
* **q069** is still refused by the number rule, as DD-063 left it.
* **Dense abstention accuracy fell from 0.167 to 0.000.** The unanswerable q007,
  once refused only because "2027" was hidden, is now answered from the
  visible title line.

STATUS.md section 9.4 has every table.

**Contrasts.**
* The regenerated Phase 6 files hold 168 contrasts:
  * 126 in the arms, 11 of them significant. Six of the 11 are a
    between-session latency effect;
  * 42 in the eval files, 10 of them significant.
* With Phases 4-5's 105, the regenerated results make 273, and every one is
  counted in STATUS.md.

**The report now names its stack.** `final-table` used to print the offline
caveat unconditionally. It now reads the stack from the stored `config.json`
(`report.stack_note`), so `final-table --root model_stack` labels model-stack
numbers as the model stack. The tuned arm's path is one constant,
`report.TUNED_DIRECTORY`.

**Disclosure, restated.** Eval has been run twice for the tuned arm:
* DD-059's 0.3 on the old system;
* this 0.6 on the new one.

Each value was chosen on dev alone. The headline table carries this caveat
(STATUS.md 9.4).

---

# DD-071 — Chunking: Structure-Aware vs Fixed, Size and Overlap, Swept on Dev by a Rule Written First

**Status:** Part 1 (the rule) committed 2026-10-11, before any chunking arm was
run. Part 2, the result, is appended after it. Issue #31. DD-070 is reserved for
the GPU model-stack write-up.

> **Offline stand-in stack throughout:** hashing embedder, scripted extractive
> generator, term-overlap reranker. No figure here is about Qwen3-4B, bge-m3 or
> bge-reranker-v2-m3, and none says how chunking behaves under them.

### Why now

EXPERIMENT_PLAN.md section 5.1 has carried "chunk size and overlap: sweep on
dev" as open since Phase 1. Every stored result uses structure-aware chunking
at 1200 characters with 150 overlap (DD-009, DD-030), a value never measured.
Chunking is also the stage most likely to explain the retrieval ceiling, and
the one an interviewer asks about first.

### Part 1 — the study, declared before looking

**System.** Baseline B (`--system hybrid`: BM25 + dense, RRF k = 60, the
term-overlap reranker), the best non-agentic system and the retrieval the
agentic system reuses. The agent loop is left out, so a chunking effect is not
mixed with controller refusals (DD-060).

**Grid.** strategy {structure, fixed} × `chunk_size` {400, 800, 1200, 1600} ×
`chunk_overlap` {0, 150}: 16 arms, each

```bash
python -m src.cli run-benchmark --system hybrid --offline --split dev   --strategy <s> --chunk-size <n> --chunk-overlap <o>   --out results/experiments/chunking/<s>_<n>_<o>
```

then `python -m src.cli sweep-table --study chunking`. Eval is not run and not
read for this decision.

**Incumbent.** `structure_1200_150`, the current default.

**Rule** (`sweeps.STUDIES["chunking"]`, the same rule in code):
1. A challenger **qualifies** when, against the incumbent on dev, its paired
   bootstrap (2,000 resamples, DD-028) shows a CI above 0 on Recall@5 **or**
   accuracy (all), and a significant regression on none of Recall@5, accuracy
   (all) or MRR@10.
2. **No qualifier:** the incumbent stays.
3. **Qualifiers:** the highest Recall@5 is chosen, then the highest MRR@10, then
   the fewest chunks (the smaller index).

Recall@5 and accuracy are the pre-declared primaries of RQ1 and RQ2 (DD-048).
MRR@10 guards against a setting that finds the page but ranks it lower.

**Reported, never deciding:**
* Recall@1 and Recall@10;
* Full-Recall@5 on multi-hop questions (n = 3 on dev; n = 6 with comparison
  questions) — too few to rank anything on;
* chunk count and indexed characters, from the new `index_stats` summary keys;
* p95 latency. Offline it is milliseconds and moves between sessions (DD-069),
  so it cannot separate arms.
* "Where structure loses": each structure arm is matched with the fixed arm at
  the same size and overlap, question by question, and counted per question
  type.

**Power, stated before the result.** Dev has 33 questions. A paired CI on 33
binary outcomes excludes 0 only when a challenger gains several questions net.
"The incumbent stays" is the likely outcome. If so, it means "no measurable
difference on this stack and this dev set", not "1200/150 is optimal".

**Sanity check.** The `structure_1200_150` arm should reproduce the dev records
of `results/hybrid/` answer for answer, because the stack is deterministic. If
it does not, the study stops and the difference is explained first.

**Fair comparison.** Page-level retrieval scoring (DD-025) makes Recall and MRR
comparable across chunkings: a gold page is found or not, however the text was
cut. The section 10 check flags the chunking fields as mismatched. That
mismatch is the treatment, so the sweep records it per arm rather than refusing.

**If a challenger is chosen,** it becomes the code default only after one eval
run of it against the incumbent. That run would be the third look at eval
(after DD-059 and DD-069), and it would be disclosed here and in STATUS.md. If
the incumbent stays, eval is not run.

### Part 2 — the result (appended after the 16 dev runs)

**Offline stand-in stack, `--split dev`, 33 questions.** The full generated
table, with every arm and every contrast, is
[`results/experiments/chunking/TABLE.md`](../results/experiments/chunking/TABLE.md)
(`table.json` beside it). Figures quoted below are copied from it.

**Sanity check passed.** The `structure_1200_150` arm reproduces all 33 dev
records of `results/hybrid/` exactly: the same answers, the same retrieved
chunks, the same correctness.

**Decision: no challenger qualifies, and the incumbent `structure_1200_150`
stays.** No eval run was made, so eval has still been looked at twice.

**The near-miss is the fixed strategy, and it is reported as one.**
* Six fixed arms reach dev Recall@5 1.000 against the incumbent's 0.933:
  +0.067 [+0.000, +0.167].
* `fixed_800_150` has the highest accuracy, 0.364 against 0.242: +0.121
  [+0.000, +0.273].
* `fixed_1200_150` improves MRR@10 significantly (+0.054 [+0.004, +0.113]), but
  MRR@10 is a guard in the rule, not a primary.

Each primary CI has its lower bound at exactly 0. The rule asks for a CI above
0, so none qualifies. The Recall@5 gain is two questions, q020 and q023, and
the rule was written to stop a two-question gain on 33 from becoming a default.
Changing the rule now that the table points at fixed chunking would be the
tuning-on-the-result DD-058 forbids. The honest reading: **on this stack and
this dev set, fixed chunking is slightly ahead but not measurably so.** It is
the first thing to re-test on the model stack.

**Finding 1: `chunk_size` is nearly inert for the structure-aware chunker.**
* Across 400-1600 its chunk count moves only from 470 to 351, and its retrieval
  figures are identical at every size and overlap except Recall@1/MRR.
* At 1200 its chunks average 387 characters (p95 1,174). Fixed chunks at 1200
  average 1,170.
* The cause: a heading starts a new chunk (DD-009, DD-061), and these PDFs'
  sections are short, so the section, not `chunk_size`, sets the length.
  `chunk_size` is only a ceiling that a few long sections reach.

So "structure 1200 vs fixed 1200" is really "≈390-character section chunks vs
1,170-character windows". The structure index has 2.8× the chunks (359 vs 130)
with about the same indexed text (138,942 vs 152,076 characters).

**Finding 2: where structure-aware chunking loses** (matched on size and
overlap, per question type; the counts are in TABLE.md):
* **Tables.** It loses Recall@5 on q020 at every size from 800 up, and accuracy
  on q043 at 7 of 8 settings and q004 and q070 at 3. Across all settings, table
  accuracy is 5 wins against 13 losses. A table gets its own chunk (DD-061), cut
  off from the sentence above it that names what the table measures. A fixed
  window keeps the two together.
* **Multi-hop.** It loses Recall@5 on q023 at 6 of 8 settings. The two hops sit
  in neighbouring short sections, and one fixed window covers both.
* **Numerical.** 0 wins against 7 losses on accuracy, almost all q068, whose
  number and the noun it measures fall into adjacent section chunks.

**Where it wins:**
* comparison accuracy, 4 wins against 0 losses;
* definition accuracy, 2 against 0;
* multi-hop accuracy, 7 against 3. A short chunk that leads with its heading
  gives the extractive generator one focused passage to copy from.

**What I would do at scale, not done here:**
* merge adjacent short sections up to `chunk_size`, so a section chunk inherits
  a fixed window's context while keeping its heading;
* attach each table's caption or preceding sentence to its chunk;
* re-run this study on the model stack, where bge-m3 embeds a 1,170-character
  window very differently from a hashing embedder.

These are recorded as follow-ups, not tried: trying them on dev now would be a
second chunking search on the same 33 questions.

**What stands.** The defaults are unchanged: structure-aware, 1200, 150.
EXPERIMENT_PLAN.md section 5.1 is closed for the offline stack.

---

# DD-072 — Hybrid Fusion: RRF k and Candidate Depth, Swept on Dev by a Rule Written First

**Status:** Part 1 (the rule and the buckets) committed 2026-10-11, before any
fusion arm was run. Part 2 is appended after it. Issue #32.

> **Offline stand-in stack throughout:** hashing embedder, scripted extractive
> generator, term-overlap reranker. The "dense" retriever here is a hashing
> embedder, which is closer to a second lexical retriever than to bge-m3. A
> result about dense vs BM25 on this stack says little about dense vs BM25 on
> the model stack, and the write-up must say so.

### Why

EXPERIMENT_PLAN.md section 5.2 has been open since Phase 4. RRF runs at
k = 60, the Cormack et al. default (DD-045), and each retriever ranks to 20
(DD-046). Neither value was measured here.

### Part 1 — the study, declared before looking

**System.** Baseline B with the DD-071 chunking (structure-aware 1200/150,
unchanged), on `--split dev`. Eval is not run and not read for this decision.

**Grid.** `rrf_k` {10, 30, 60, 100} × `candidate_k` {10, 20, 40}, giving 12 arms
named `k<rrf_k>_c<candidate_k>`. Two references keep fusion's reranker and
change `retrieval.retrievers` alone: `dense_only` (`--no-hybrid`) and
`bm25_only` (`--lexical-only`). All go into `results/experiments/fusion/`.
`sweep-table --study fusion` makes the table.

**Incumbent.** `k60_c20`, the current default.

**Rule** (`sweeps.STUDIES["fusion"]`):
1. A grid arm **qualifies** when its dev paired-bootstrap CI against the
   incumbent is above 0 on Recall@5 **or** MRR@10. It must also show no
   significant regression on Recall@5, MRR@10 or accuracy (all).
2. **No qualifier:** the incumbent stays.
3. **Qualifiers:** highest Recall@5, then highest MRR@10, then the smaller
   `candidate_k`, which is the cheaper one.
4. The two references are reported and never chosen. A one-retriever system
   is the ablation DD-057 already measured, not a fusion setting.

Recall@5 and MRR@10 are what fusion can move. Accuracy is a guard, so a
better ranking that hurts answers cannot win.

**Which retriever wins on which questions** (`fusion-wins`, descriptive,
outside the rule). On the incumbent arm, for each answerable dev question, it
takes the rank of the first gold page in three lists: the dense list, the BM25
list and the fused list. All three are read *before* reranking, from the
stored candidate ids, so the reranker's reordering does not hide which
retriever surfaced the page. Results are tallied per question type and per
bucket.

**Buckets, fixed now from the questions and gold pages alone** (no system
output is read; `fusion-wins --buckets-only`):
* **numeric** — question type `numerical` or `table`;
* the remaining answerable questions are cut into terciles by *overlap*: the
  share of the question's content terms that appear on its gold pages, using
  the harness's tokenizer (`metrics.content_tokens`). The dev cut points are:
  * **lexical** — overlap ≥ 0.6471;
  * **paraphrase** — overlap ≤ 0.5556;
  * **mixed** — in between.
* Dev counts: numeric 8, lexical 8, mixed 5, paraphrase 9. The 3 unanswerable
  questions have no gold page and are left out.

**Disclosure about the buckets.** The first draft also counted any question
containing a digit as numeric. That put 18 of 30 in one bucket, including
definition questions that only name a year or a section number. It was
narrowed to the two numeric question types before any fusion arm was run, and
no result had been read.

**Power.** 33 dev questions again. A paired CI above 0 needs several questions
to gain net. As in DD-071, "the incumbent stays" is the likely outcome, and if
it does, it means "no measurable difference here". Each bucket has 5-9
questions, so the bucket tallies are counts to read, not effects.

**If a grid arm is chosen,** it becomes the default only after one eval run,
which would be the third look at eval, disclosed here and in STATUS.md. If the
incumbent stays, eval is not run.

### Part 2 — the result (appended after the 14 dev runs)

**Offline stand-in stack, `--split dev`, 33 questions.** Generated tables:
[`results/experiments/fusion/TABLE.md`](../results/experiments/fusion/TABLE.md)
(`sweep-table --study fusion`) and
[`results/experiments/fusion/WINS.md`](../results/experiments/fusion/WINS.md)
(`fusion-wins`). The figures below are copied from them.

**Decision: no arm qualifies, and the incumbent `k60_c20` stays.** No eval
run was made, so eval has still been looked at twice.

**Finding 1: with the reranker on, RRF k and candidate depth are inert.**
* All 12 grid arms match the incumbent on every metric and every question:
  every contrast is +0.000 [+0.000, +0.000].
* The fusion setting does change the fused list. k = 10 and k = 100 order the
  pre-rerank top 5 differently on 6 of 33 questions (pre-rerank MRR 0.786 at
  k = 10 vs 0.783 at k = 60).
* The reranker then re-sorts the fused top 20 (DD-046), so every setting ends
  at the same final ranking.
* Candidate depth changes nothing either. Each benchmark document is indexed
  on its own, and its candidate pools are small enough that the fused top 20
  holds the same chunks at depth 10, 20 or 40.

So on this system RRF k is a parameter of an intermediate list that the next
stage overwrites. Fusion settings would matter with the reranker off, or with
a pool larger than the reranker's window. Neither was swept, and sweeping
either now would be a second search on the same 33 questions.

**Finding 2: fusion beats either retriever alone, by one question each.**
* `dense_only` and `bm25_only` both reach Recall@5 0.900 against fusion's
  0.933 (−0.033 [−0.100, +0.000]), each missing one question fusion finds.
* MRR@10: BM25-only 0.762, dense-only 0.789, fused 0.796.
* None of these is significant. This agrees with the 76-question Phase 4
  result, where hybrid's only significant gain over dense was MRR@10.

**Which retriever wins where** (incumbent arm, pre-rerank lists,
descriptive):

| bucket | n | dense wins | ties | BM25 wins |
| --- | ---: | ---: | ---: | ---: |
| lexical | 8 | 0 | 8 | 0 |
| mixed | 5 | 0 | 4 | 1 |
| numeric | 8 | 2 | 5 | 1 |
| paraphrase | 9 | 2 | 5 | 2 |

* **Lexical questions are all ties.** When the question's words are on the
  page, both retrievers rank it the same.
* **The disagreements are in numeric and paraphrase questions,** split almost
  evenly: 4 dense wins and 3 BM25 wins out of 17.
* q043 (table) and q014 (explanation) are found at rank 1 by BM25 only, or far
  higher by BM25.
* q020 (table) and q051 (paraphrase) are found by dense only. q051 has
  question-page overlap 0.000, so BM25 cannot find it at all.
* That split is the case for keeping both retrievers, even though neither
  single-retriever loss is significant.

**Caveats, stated with the result.**
* The stored candidate lists hold the top 5 of each retriever, so the wins
  table compares ranks 1-5 only. A page "not found" may sit at rank 6-20.
* This stack's "dense" retriever is a hashing embedder: hashed term counts
  with IDF weighting. It is close to a second lexical retriever, which is why
  lexical questions tie. With bge-m3, the paraphrase bucket is where dense
  should pull ahead, and that is the first thing to check on the model stack.
* Each bucket has 5-9 questions, so these are counts, not effects.

**What I would do at scale.**
* Sweep fusion with the reranker off, and with a reranker window smaller than
  the fused pool, so that the fusion setting decides what the reranker sees.
* Measure the reranker's latency per pair. If fusion order is overwritten
  anyway, the cheaper lever is the reranker window (`reranking.candidates`),
  which sets how many pairs the cross-encoder scores.

**What stands.** Defaults unchanged: RRF k = 60, `candidate_k` = 20.
EXPERIMENT_PLAN.md section 5.2 is closed for the offline stack.

---

# DD-074 — Stale and Conflicting Sources: Version Metadata, Conflict Detection and a Declared Answer Policy

**Status:** Accepted 2026-10-11 (issue #34). The project owner delegated the
open decision and asked for implementation without further review. The policy
in section 3 and the metrics in section 6 are fixed by this DD *before* the
conflict suite exists. DD-075 reports the measurement.

> Any figure produced under this design on the offline stack comes from the
> rule-based detector and the scripted generator, and will be labelled so.
> The LLM detector is built for the model stack and is not measured until the
> GPU run.

### The problem

Today the system assumes every indexed PDF is current and that no two PDFs
disagree. Two failure modes follow:
* **Stale:** a question about a figure that changed between the 2023 and 2024
  editions of a report is answered from whichever chunk ranked first. That can
  be the old one, and nothing tells the user.
* **Conflicting:** two sources state different values for the same claim. The
  generator picks one silently, or merges them.

Neither case can occur in the current benchmark, because it indexes one PDF
per question. That is why it needs its own suite (section 5).

### 1. Document version metadata

Each document gets a `DocumentVersion` record in `Document.metadata["version"]`:

```text
{date: ISO date | null, precision: day | month | year | null, label: str | null,
 source: user | pdf_metadata | filename | unknown, raw: str | null}
```

Every chunk reaches it through its `document_id`. It is recorded in
`index_stats`, in each retrieved chunk's record, and in the trace.

**Resolution order: user > PDF metadata > filename > unknown.** The first
source that yields a date wins, and `source` records which one it was.

* **User-supplied** at index time:
  * `index_documents(..., versions={"report.pdf": "2024-03-01"})`;
  * a `--doc-date file.pdf=2024-03-01` flag;
  * an optional "Document dates" field in the chat app;
  * the suite's `documents_metadata.json`.
  A free-text label ("v2", "FY2024") is kept beside the date. A label alone
  orders nothing.
* **PDF metadata:** `CreationDate`, not `ModDate`, because a re-save changes
  ModDate without changing the content. The PDF date syntax is
  `D:YYYYMMDDHHmmSS+HH'mm'`, with every field after the year optional.
* **Filename:** the first year (19xx/20xx), optionally followed by a month,
  standing as its own token, so `report_2024.pdf` yields 2024 and `v20240.pdf`
  yields nothing. A year alone is recorded with precision `year`, so 2024 vs
  2024-03 compares at year precision only.

**Decided: user > metadata > filename** (the owner delegated this call). The
order puts the user above the metadata. Your brief listed metadata first, then user, then filename. The
case for the user first, from this repo: `benchmark/documents/doc1.pdf` has
`CreationDate` 2026-07-06, the day it was downloaded and re-exported, not the
date of its content. Metadata dates are often export dates, and a user who
bothered to type a date knows better. The case for keeping metadata first: it
needs no input, and a user can mistype. A mistyped date is recorded with
`source: user`, so it is visible in the trace and in the chat status panel.

### 2. Conflict detection

Detection runs after retrieval and reranking, before generation, on the
evidence the generator would see. It runs only when that evidence comes from
two or more documents. Same pattern as the other agents (DD-055):
* a `ConflictDetector` protocol in `src/agents/conflicts.py`;
* `RuleBasedConflictDetector` (offline, labelled
  `local/rule-based-conflict-detector`);
* `LLMConflictDetector` (model stack, JSON reply). A parse failure is recorded
  as `unavailable` and asserts no conflict.
* `build_conflict_detector(config, backend)` builds whichever applies.

Model calls are counted as in DD-055.

**Rule path (offline).**
1. Split each evidence chunk into sentences. Keep a sentence only if it shares
   at least one content term with the question.
2. Pull each sentence's **values**:
   * numbers with their unit or percent sign, normalised (`1,200` = `1200`,
     `12 %` = `12%`);
   * dates (year, month-year, full date);
   * entity spans: capitalised multi-word runs not at sentence start.
3. A sentence's **anchor** is its content terms with the values removed.
4. Two sentences from **different documents** make the **same claim** when
   their anchors' Jaccard overlap is at least τ. They **conflict** when they
   make the same claim and their values of one kind differ: a number vs a
   different number, a date vs a different date, or an entity vs a different
   entity.
5. Output per conflict:
   * the claim (anchor terms);
   * per side: document, version, sentence, value, chunk id;
   * the kind (number, date or entity).

τ is the one tuned value. It is chosen on the suite's dev split by a rule
fixed now: the highest detection F1, with ties going to the higher τ (fewer
false conflicts), from τ in {0.3, 0.4, 0.5, 0.6, 0.7}. The default before
tuning is 0.5.

**LLM path (model stack).** The same input pairs: sentences from different
documents that share a question term, capped at 6 pairs. The prompt asks, per
pair, whether they make the same claim and disagree. The reply is
`{"conflicts": [{"pair": i, "claim": str, "kind": "number|date|entity"}]}`.
Values are re-extracted from the sentences by code, not taken from the model.

### 3. Answer policy, declared now

| Situation | Behaviour |
| --- | --- |
| No conflict | Unchanged. |
| Conflict, both dates known, they differ | **Answer from the newer source and say so.** Older-side evidence for that claim is withheld from the generator. Code appends one sentence, "Note: {older doc} ({date}) reports {old value}; the newer {newer doc} ({date}) supersedes it.", which cites both. Citations are resolved by code, as everywhere else (DD-031, DD-062). |
| Conflict, either date unknown, or the dates equal at their shared precision | **Refuse,** using the canonical sentence (DD-043, so abstention scoring is unchanged), followed by "The sources disagree:" and both claims, each cited. |
| Several conflicts | Each is handled by the rows above. If any one refuses, the answer refuses. |

The answer never says which value is "right". It says which is newer.
"Newer supersedes" is a policy for revised documents, such as reports and
versions. It is wrong for two independent sources of the same date, and that
case refuses.

### 4. Surfacing

* **Per-question record and agent trace:**
  * `conflicts: [...]` with both sides;
  * `conflict_policy: none | prefer_newer | refused`;
  * each document's `version` with its `source`;
  * `conflict_detector`, labelled as a rule or a model.
* **Chat UI** (`src/chat/ui.py`):
  * `format_answer` gains a "Sources disagree" block listing each conflict,
    which side was used and why;
  * `format_trace` gains a "Conflicts" section;
  * the status panel shows each indexed document's version date and its
    source, so "unknown" is visible before anyone asks.
* **Config:** `conflicts.enabled` (default **off**), `conflicts.detector`
  (`rule`/`llm`), `conflicts.anchor_threshold` (τ) and
  `conflicts.policy = "prefer_newer"`. **Off by default**, so every stored
  76-question result, and the tests that compare against them, stay valid.
  The chat app turns it on, because a chat session indexes several PDFs.

### 5. The conflict benchmark (a separate suite)

* **Location:** `benchmark/conflicts/`, in its own `questions.json`,
  `documents_metadata.json` and `documents/`. The 76-question set, its splits
  and every stored result are untouched.
* **Fixtures:** made by `benchmark/conflicts/build_fixtures.py`, using pymupdf
  as `tests/pdf_fixtures.py` does. The text is self-written and fictional
  ("Harbour Vale Water Authority"), and the PDFs are dedicated CC0, stated in
  each PDF's text.
  1. `annual_report_2023.pdf`: CreationDate 2024-02.
  2. `annual_report_2024.pdf`: CreationDate 2025-02. The same structure, with
     about 8 figures changed (customers, leakage %, budget, the chief engineer's
     name, a completion date) and about 6 unchanged.
  3. `press_release_2024-06.pdf`: dated by filename only. It restates two 2024
     figures, one of them differently.
  4. `board_memo.pdf`: no metadata date and no date in the filename. It
     contradicts one figure, so that claim must refuse.
  5. `audit_note.pdf`: no metadata date. Its date is user-supplied in
     `documents_metadata.json`, to exercise the user source.
* **Questions:** 20, each with:
  * `documents`: the PDFs indexed together for it;
  * `answer`;
  * `evidence_pages` per document;
  * `conflict: bool`;
  * `expected_behavior`: `answer_newer`, `refuse` or `no_conflict`;
  * `gold_winner_document`, for `answer_newer` only.
  The planned mix:
  * 9 `answer_newer`: numbers, dates and one entity;
  * 4 `refuse`: an unknown date, or equal dates;
  * 7 `no_conflict` controls: the same value in both, a figure in one document
    only, or a different claim with a similar anchor (the false-positive trap).
* **Split:** 8 dev / 12 eval. τ is tuned on dev. Eval is run once and reported
  whatever it shows.
* **Harness:** a question with `documents` is answered over an index of those
  documents (`index_documents`). This needs one new harness path: questions
  are grouped by their document tuple instead of by one document.
  `validate-benchmark` accepts the new optional fields, and the old schema is
  unchanged.

### 6. Metrics, named now

With 95% bootstrap CIs (DD-028), on the suite's eval split (dev figures only
to choose τ):
* **Detection precision / recall,** question level: detected (at least one
  conflict) vs gold `conflict`.
* **Correct-source rate,** over `answer_newer` questions: the answer is
  correct against the newer value (DD-036 deterministic correctness), **and** a
  citation resolves to `gold_winner_document`.
* **Answer accuracy on conflict questions:** DD-036 correctness for
  `answer_newer`, abstention for `refuse`.
* **False-conflict rate on the normal benchmark:** the 76 questions answered
  with **all 5 benchmark PDFs indexed together** and conflicts on. These five
  PDFs are unrelated, so every flagged question is a false conflict. Only this
  rate is read from that run. Its other numbers mix in distractor documents
  and are not comparable to stored results. They are not reported as a
  system result, and they count as no look at eval for any tuning. The rate is
  reported over all 76 questions, and over dev only.

**Floors stated now:**
* the scripted generator copies sentences, so accuracy on `answer_newer` is
  capped by whether the newer sentence is in the evidence at all;
* the rule detector cannot see a conflict whose two sides share few words
  ("headcount" vs "number of staff"). That is the case the LLM path exists
  for, and on the offline stack it is a known miss, counted, not hidden.

### Alternatives considered

* **Always prefer the newest document wholesale,** dropping older documents
  from retrieval. It is simple, but it throws away everything the old
  edition says that the new one does not.
* **Show both values and let the user decide, never refusing.** It is honest,
  but it pushes the judgment onto the user even when the dates settle it.
* **LLM-only detection.** It would leave the offline stack untestable, against
  DD-055's principle that every agent decision has a rule-based stand-in.
* **Timestamp-free source ranking** (trust scores per source). There is no
  data to set them from.

### Delivery (after approval)

Two PRs, at the owner's request to move fast:
1. the feature: version metadata, the detector, the policy, the trace and the
   chat UI;
2. the suite, the multi-document harness path, the metrics and DD-075.

DD-075 then records τ chosen on dev, the eval result and the false-conflict
rate.

## DD-076. Safety limits for local questions and uploads

An unavailable verifier refuses the answer by default. Setting
`agents.on_verifier_unavailable` to `mark_unverified` releases a visibly
labelled answer. A failed verdict still follows the existing regeneration
and refusal policy. Every model call carries the document-as-data rule.

The default deadline is 60 seconds per model call and 180 seconds per
question, including follow-up rewriting, retrieval and verification. Both
are configurable. Token and iteration counts alone cannot bound a stalled
call. The caller stops waiting at the earlier deadline. A native call can
continue until it returns. Local transformer models share one slot during that time,
and at most four question workers run in one process.

Uploads default to 32 MiB and 200 pages. Encrypted files require a decrypted
copy. OCR accepts up to 20 image pages requiring recognition and 20 million
pixels per rendered page. Each image is released before the next is rendered.
These are initial resource limits for the local app. They still need measurement
on the deployment GPU. See `IngestionConfig` and `GenerationConfig`.

The safety tests block a model, expire a chat rewrite, inspect every model
prompt and submit rejected files to both parsers. The agent tests exercise
both verifier policies. JSON logs carry a request ID without copying prompts,
answers or document text.

## DD-077. Store PDFs and indexes by owner in Postgres

The persistent library uses Postgres 16 and pgvector. Each owner stores one
copy of a PDF's bytes per SHA-256. The cache key for parsed chunks and
embeddings adds the RAG configuration fingerprint and a required code version.
Versions can share an index. Deletion removes file data and chunks after the
last version stops referencing them. These changes commit in one transaction.
Concurrent writes for one owner take a row lock before they check the cache,
so a duplicate upload waits for the first upload to finish.

Every library query uses an owner ID. Composite foreign keys prevent links to
another owner's records. A transaction-local setting limits row-level security
policies to that owner. Runtime connections must use a role without
`BYPASSRLS` or superuser rights.

Dense retrieval uses the existing vector-store interface. The 1,024-dimension
index can use HNSW. Other dimensions use exact search. Exact search also fills
short results from the approximate path when filters leave too few hits.
BM25 is rebuilt from the requested versions for each question. The persistent
offline embedder uses fixed term weights so an embedding stays valid across
uploads and restarts. The existing in-memory benchmark keeps its corpus IDF.

Keeping PDFs in Postgres makes saving and deleting them atomic with their
versions. It keeps the first deployment to one database and makes backups
larger. A shared index across users would complicate isolation and deletion,
so deduplication is limited to each owner.

Install with `python -m pip install -e ".[postgres]"`. Set `DATABASE_URL`
for a migration role and run `python -m alembic upgrade head`. To run the
integration tests, check `docker info`, set `RAG_TEST_DATABASE_URL` to a
disposable Postgres 16 server with pgvector and run
`python -m pytest tests/test_postgres_library.py -o addopts="" -q`.

## DD-078. Keep API sessions and upload jobs in Postgres

The FastAPI app uses Argon2id passwords and database sessions. Cookies carry
an opaque session token, and Postgres stores only its hash. State-changing
requests with a session also need a CSRF token. Roles live on the user row
and do not bypass owner checks. Redis counts login attempts and questions
across API processes. The daily quota resets at midnight UTC.

An upload transfers a raw `application/pdf` body. The API reserves its
bytes and saves the upload and job together before enqueueing its ID in arq.
The worker can re-enqueue pending jobs from Postgres after a Redis failure.
The ingestion subprocess has a wall-clock limit and a POSIX address-space
limit. The completed job and new index commit together. This avoids leaving
the user with a failed job after a version has already been published.

The ask endpoint opens an SSE stream and sends a heartbeat while the
pipeline works. It publishes the answer and citations after verification
and saves the exchange in Postgres first. This keeps unverified drafts out
of the stream. The API uses one OpenAI-compatible client per process and
loads the embedder and reranker at startup.

Install with `python -m pip install -e ".[postgres,api,models]"`. Run the
migrations with a migration role, then set `DATABASE_URL` to the application
role, `REDIS_URL`, and `RAG_CODE_VERSION` in both processes. Start the API
with `uvicorn src.api.app:create_app --factory` and start the worker with
`arq src.api.worker.WorkerSettings`. Use HTTPS for the secure cookies.
`RAG_OFFLINE=1` enables the CPU stand-ins for integration tests.

Register and log in with JSON fields `email` and `password`. Use the
returned CSRF token as the `X-CSRF-Token` header for logout, uploads,
deletes, and questions. Upload to `POST /documents?filename=report.pdf`
with `Content-Type: application/pdf`. The optional `document_id` attaches
the upload as a new version. Check the returned job ID at `GET /jobs/{id}`.

`POST /ask` accepts JSON with `question`, `version_ids`, and an optional
`chat_id`. The stream sends `start` with the chat ID, then `answer` or
`error`. Read saved exchanges at `GET /chats/{id}/messages`.

## DD-079. Render the document workspace in FastAPI

FastAPI serves Jinja templates and local htmx assets. The browser reuses the
API session and CSRF token for changes. htmx refreshes the document list
and job status. An XMLHttpRequest reports PDF transfer progress, and a
stream reader handles verified answers from the existing SSE endpoint.
Jinja autoescapes saved messages. The live conversation inserts answer text
with `textContent`. A content security policy limits the UI to local scripts.

A citation link carries its version ID, chunk ID, and page number. The
server checks all three against the owner-scoped index before loading the
source PDF. The viewer matches the stored passage to page words and paints
their rectangles. OCR pages use English OCR coordinates when available.
The viewer also shows the stored passage and links to the original PDF at
the cited page when it cannot locate a highlight. No page or highlight is
chosen by the model.

The worker retains the upload filename in its job row so indexing and failure
statuses are identifiable after the staged PDF bytes are removed. The API
uses up to five saved exchanges when all their cited versions are still
selected. This reuses the original chat rewriter.

Server rendering keeps the web assets in the Python package and avoids a Node
build. Serving htmx from the same origin keeps the workspace independent of
CDN availability. Version 2.0.11 is vendored with its upstream license.

After the browser flow passed, the FastAPI workspace replaced the Gradio app.
The `chat` command starts FastAPI. Colab still supports local question
examples and the follow-up conversation through `ChatSession`.

## DD-080. Decline answers below the reranker score floor

Check the highest raw reranker score among the evidence about to be sent to
the generator. For a passage found by several queries, use its best score
from those queries. The check reuses scores the reranker already computed
and does not affect retrieval or rank fusion. Below the floor, return the
standard refusal before calling the generator. The basic retrieval threshold
remains separately configurable for callers who use it.

Term overlap and cross-encoder logits have different scales. Tune the offline
term-overlap floor independently. The cross-encoder floor is opt-in until a
model-backed dev run can calibrate it. Dense retrieval and reranker-off runs
bypass the reranker floor.

### Offline dev decision rule

Run hybrid and agentic on the dev split with the floor off and at 0.10, 0.20,
0.35, and 0.50. Reject a candidate that lowers answerable accuracy or increases
answerable refusals in either system. Among the rest, choose the floor with
the largest combined gain in correct refusals on unanswerable questions, with
ties going to the lower floor. If none improves refusals, use 0.01 only if it
passes the same checks. This catches zero-overlap evidence. Leave the floor
disabled if that fallback also fails. Report paired 95% bootstrap intervals
against the floor-off run. Use the offline stand-in stack and the dev split
throughout.

### Dev results

The rule selected the 0.01 floor. For hybrid and agentic, answerable
accuracy stayed at 8/30. Correct refusals stayed at 0/3 for hybrid and 1/3
for agentic. The paired 95% intervals for the change in answerable accuracy,
answerable refusals, and correct refusals were all [0.000, 0.000].
There were no changed questions at this floor. The 0.35 and 0.50 floors
caught more unanswerable questions but also refused more answerable ones.
With three unanswerable questions, this run gives limited coverage.

Use `--reranker-min-score` to set the floor or `--no-reranker-floor` for the
reference arm and to reproduce the archived Baseline B. The API reads
`RAG_RERANKER_MIN_SCORE`. Changing the floor changes the run fingerprint
and keeps the stored index usable.

## DD-081. Flag question terms missing from the evidence

Before agentic generation, compare explicit numbers and likely names in the
question with the exact passages selected for the prompt. Reuse the rule
agents' number tokens and compare names case-insensitively. A capital at the
start of the question alone is ambiguous. Number matching handles the
tokenizer's thousands separators. This check is a lexical hint and may miss
lowercase names or alternate spellings.

When terms are absent, put a bounded list before the evidence. Ask the model
to prefer the standard refusal if answering depends on those terms. The
scripted backend uses the hint to refuse. An advisory prompt lets the model
consider equivalent wording that is explicitly supported. Baselines keep the
reference prompt. Use `--no-missing-term-hint` for the agentic reference run.
The feature changes the generation prompt and run fingerprint. Existing
indexes can be reused.

Compare both settings on the offline dev split. Report paired 95% intervals
for answerable accuracy, answerable refusals, and correct refusals. This
comparison measures the heuristic with the scripted backend. The targeted
checks cover missing terms, present terms, and truncated evidence.

### Dev results

On the 33-question offline dev split, measured answerable accuracy went from
8/30 to 7/30 (paired change −0.033, 95% CI [−0.100, 0.000]). Answerable
refusals went from 4/30 to 5/30 (change +0.033, 95% CI [0.000, 0.100]).
Correct refusals stayed at 1/3 (change 0.000, 95% CI [0.000, 0.000]).

The changed question asked about student S17. The prompt evidence lacked
S17, so the hinted run refused. The reference run quoted rows S1 through
S7. The scorer credited the reference answer despite the wrong rows and
the missing six-year value (bug #13). Keep the hint enabled to follow the
grounding rule.

## DD-082. Verify one hybrid answer before escalating

Adaptive runs one hybrid query with reranking and attempts one grounded
answer. It returns a cited answer after the verifier passes it. A refusal,
missing citation, failed verdict or unavailable verifier sends the question
through the existing agentic loop with the same deadline. The loop can reuse
the original query's ranking. A conflict refusal with unresolved source dates
ends the request so a different ranking cannot bypass the version policy.

The answer record reports which path ran and includes both attempts in the
cost and latency figures. The benchmark scores the ranking used by that path.
The adaptive mode shares stored indexes with agentic when the index settings
and code version match.

Use `--system adaptive` in the CLI or `RAG_RETRIEVAL_STRATEGY=adaptive` for the
API. Agentic remains the API default until the P5.5 dev comparison meets its
decision rule. Tests cover first-pass verification, fallback, index reuse
and unresolved conflicts.

## DD-083. Calculate with cited table cells

Agentic and adaptive recognise explicit English arithmetic requests. The
selector gets the table headers and complete rows visible in the selected
evidence. It returns evidence, row and column coordinates. The calculator
looks up each value, checks operand counts and units, and uses decimal
arithmetic. It emits citations through the normal evidence markers and
records the operands alongside the result.

The calculator handles sums, differences, subtraction, unitless products,
ratios, averages and percent change from a positive starting value. It
refuses invalid plans, missing cells, mismatched units and division by zero.
The verifier accepts answers produced by the calculator because code checked
every operand. The conflict policy still applies before selecting cells.
Asking the model to compute directly would leave the result and the choice
of cells harder to check.

The offline stand-in selects explicitly named rows and columns. The CLI
flag `--no-table-calculator` restores the reference behaviour. Changing the
calculator setting changes run fingerprints while allowing index reuse.
Tests exercise cross-page citations, truncated evidence, malformed plans
and the end-to-end agentic and adaptive paths.

## DD-084. Decide whether adaptive should become the default

Run the current agentic and adaptive strategies on the same dev questions.
Use the same model stack and settings, including the reranker floor,
missing-term hint and table calculator. Run agentic first, then adaptive,
in fresh processes on the same machine without overlapping the two runs.
Keep timings for the request path measured by the harness. Start with
the local offline stand-in stack. Its results apply only to that stack.

Use the existing paired percentile bootstrap by question (2,000 samples,
seed 42, 95% confidence intervals). All differences are adaptive minus
agentic. Promote adaptive only on a stack that satisfies every gate:

| Gate | Requirement |
|---|---|
| Valid comparison | Both runs cover the entire dev split, the question IDs match, both runs finish without per-question execution errors, and the strategy is the only config change |
| Answerable accuracy | Point difference is at least 0 and the lower CI bound is at least −0.05 |
| Token faithfulness | Point difference is at least 0 and the lower CI bound is at least −0.03 |
| Safety | No increase in the point estimates for false answers on unanswerable questions, refusals on answerable questions, or unsupported answers |
| Cost | The upper paired CI bound for mean latency is below 0, and neither observed P95 latency nor mean generation-model calls increases |

The accuracy and faithfulness bounds limit how much uncertainty we will
accept around an observed result that holds quality. The cost gate makes
the default switch earn its purpose. Report the sample sizes and intervals
even when a gate fails. Keep the agentic default for any stack that fails
or has no comparison. The production model-backed default requires its
own passing run because the stand-ins do not measure remote model costs
or model-backed answer quality.

Reproduce the offline comparison from the repository root with fresh
output directories:

```powershell
$adaptiveStudy = Join-Path ([IO.Path]::GetTempPath()) ("rag-adaptive-dev-" + [guid]::NewGuid())
python -m src.cli run-benchmark --offline --system agentic --split dev --out "$adaptiveStudy/agentic"
python -m src.cli run-benchmark --offline --system adaptive --split dev --out "$adaptiveStudy/adaptive"
python -m src.cli compare-runs --baseline "$adaptiveStudy/agentic" --system "$adaptiveStudy/adaptive" --split dev --out "$adaptiveStudy/comparison.json"
```

### Offline dev results

Both arms completed the same 33 dev questions without execution errors.
The hashing embedder, term-overlap reranker, scripted generator and rule
agents ran on CPU with Python 3.13. The strategy was the only config change.

| Metric | Pairs | Agentic | Adaptive | Paired change [95% CI] |
|---|---:|---:|---:|---:|
| Accuracy overall | 33 | 8/33 | 7/33 | −0.030 [−0.091, 0.000] |
| Accuracy on answerable questions | 30 | 7/30 | 7/30 | 0.000 [0.000, 0.000] |
| Token faithfulness | 33 | 0.818 | 0.879 | +0.061 [0.000, +0.152] |
| False answers on unanswerable questions | 3 | 2/3 | 3/3 | +0.333 [0.000, +1.000] |
| Refusals on answerable questions | 30 | 5/30 | 4/30 | −0.033 [−0.100, 0.000] |
| Unsupported answer rate | 33 | 0.000 | 0.000 | 0.000 [0.000, 0.000] |
| Mean latency (seconds) | 33 | 0.023519 | 0.007974 | −0.015545 [−0.020866, −0.010986] |
| Mean generation calls | 33 | 0.848 | 1.061 | +0.212 [+0.091, +0.364] |

Observed P95 latency was 0.0579 s for agentic and 0.0181 s for adaptive.
Adaptive used the first pass for 27 questions and the full loop for six.
The accuracy and faithfulness gates passed. The safety gate failed on an
extra false answer. In dev question q057, first-pass verification passed
an excerpt about a current employer for a question about the previous
employer (bug #14). The cost gate failed on mean calls.

Keep agentic as the default. Adaptive remains available for opt-in use.
There was no model-backed comparison.

## DD-085. Reuse the isolated ingester and write embeddings in batches

The arq worker sends one claimed job at a time to a persistent child process.
The child applies its memory limit before loading models and reuses one
embedder and database engine. The API reuses its startup embedder, reranker
and generation backend. The model server manages its own model lifetime.

The worker enforces a deadline for every job, including the initial child
launch. It terminates the child on timeout or cancellation. It also discards
a child that reports a memory limit or fails to acknowledge a job. The next
job can start a new child. A finished job keeps its committed result if the
worker loses the acknowledgement. The child exits on shutdown when its input
closes.

The library embeds and writes one batch at a time inside the existing upload
transaction. `WORKER_EMBEDDING_BATCH_SIZE` defaults to 8 and controls the
worker's model and write batches. Batch size changes keep stored index keys.
A failure in any batch rolls back the entire upload. Moving ingestion into
the arq process would share model weights, and a stuck job could take down
the queue worker. The child keeps that isolation.

## DD-086. Cache verified answers and stream released text

Redis holds cited answers that passed verification for five minutes. The
key hashes the account, selected version IDs, question, relevant chat turns,
model configuration, code version, and current library revision. Successful
publication and deletion update the account's library revision in the same
PostgreSQL transaction. Old keys expire on their own. This avoids a second
write that could be lost when Redis is down. A failed answer-cache read or
write leaves generation and history available when the request rate limiter
is healthy.

The model client reads response deltas and requires a completed response.
The API releases answer text in `token` events only after the pipeline has
finished and the selected versions have been checked again while saving
history. This lets the verifier refuse or replace any draft before it
reaches the client. The final `answer` event still contains the full text,
resolved citations, and conflict information. The API evidence limit counts
truncation markers and separators in the rendered evidence. The stored index
key and historical benchmark formatting stay compatible with previous runs.

`/metrics` exposes `rag_ask_latency_seconds` and
`rag_ask_first_token_seconds` histograms. The first-token timer ends when
the API emits its first answer text event, after verification and history
save. `rag_ask_latency_quantile_seconds` exposes p50 and p95 for the latest
1,024 completed answers per process. Use the histogram buckets to compute
percentiles across multiple instances.

Integration tests check cache hits, chat and configuration scope, committed
upload and delete invalidation, Redis fallback, and answer release when a
source is deleted concurrently. Transport tests cover retries and a partial
completion. Generation tests check that the rendered evidence fits its cap.

## DD-087. Build a non-root Docker image for the app

Use the Python 3.13 slim Debian image pinned by digest for both build and
runtime. A build stage uses a digest-pinned uv image to install the app and its
dependencies into a virtual environment. The final stage copies that
environment and the Alembic migrations. The build context includes only the
files needed by the image. The runtime includes Tesseract with English data
and gives the non-root user write access to `HF_HOME=/data/hf`.

Use CPU PyTorch for embedding and reranking in the app. The separate model
server can use the GPU for generation. The `retrieval-models` extra keeps
CUDA and local-generation packages out of the app image. The `models` extra
adds the packages needed by standalone generation. Model files can be provided
through the Hugging Face cache volume.
[uv PyTorch builds](https://docs.astral.sh/uv/guides/integration/pytorch/)

The default command starts Uvicorn directly so it receives shutdown signals.
Docker checks `/health` to detect a stopped or unresponsive API. `/ready`
checks PostgreSQL, Redis, and the model server so a dependency outage can
remove the API from service without forcing a restart. A worker can use the
same image with its own command and health policy.
[Docker health checks](https://docs.docker.com/reference/dockerfile/#healthcheck)

The image smoke test checks the runtime user, the writable model cache, OCR,
installed assets, Alembic, and the distinction between liveness and readiness.

## DD-088. Deploy one Compose stack with a choice of model server

The app image runs the API, worker, and one-shot migration job. PostgreSQL and
Redis must pass their health checks before dependent services start. The
migration job applies Alembic and grants the runtime role access to the app
tables in one transaction. The API and worker use a non-superuser login with
row-level security and no access to the Alembic version table. PostgreSQL
receives passwords through libpq so URL punctuation in the password needs no
encoding. A readiness check for the API and an arq health check for the worker
let Compose wait for the stack to be ready.
[Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/)

Only the API publishes a host port, on loopback by default. PostgreSQL, Redis,
and model caches use named volumes. Redis uses append-only persistence. The
default model server is Ollama and a one-shot job pulls the configured model.
The vLLM profile uses the same served model name and reserves the GPU for one
inference server. The CPU override runs offline models for development and CI
with the same database, job queue, and API.
[Compose GPU reservations](https://docs.docker.com/compose/how-tos/gpu-support/)

## DD-089. Lock the deployment and restore backups into a new database

The app image installs dependencies with `uv sync --locked` using the CPU
PyTorch extra. The standalone generation extra retains its own torch source.
The lockfile and pinned build backend make Python dependency selection
repeatable.
[uv Docker builds](https://docs.astral.sh/uv/guides/integration/docker/)

The Compose prefetch job uses the normal embedding and reranking loaders to
fill the shared Hugging Face cache with pinned weights and tokenizers. The API
and worker read that cache in offline mode. The vLLM profile pins a separate
generation checkpoint and includes its revision in the answer cache key.
When upgrading from an unpinned embedding configuration, re-index the old
model-backed documents. A change to the reranker revision refreshes answer
cache keys and preserves stored vectors. Historical offline benchmark keys
and prompts are unchanged.
[BGE-M3 weights](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181)
[BGE reranker weights](https://huggingface.co/BAAI/bge-reranker-v2-m3/tree/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e)
[Qwen generation weights](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/tree/cdbee75f17c01a7cc42f958dc650907174af0554)

The backup script streams a PostgreSQL custom archive through Compose and
publishes it only after the dump succeeds. Restore checks the archive format,
creates a new database, and loads it in one transaction. Switching
`RAG_DB_NAME` applies migrations and recreates app grants before starting
against restored data. An in-place restore would require overwriting the
active database and would prevent verification before cutover.
[PostgreSQL dump and restore](https://www.postgresql.org/docs/16/backup-dump.html)

## DD-090. Gate CI on tested, locked builds

The Python matrix installs its dependencies from the uv lockfile. Ruff
lints the app and scripts, and CI checks the formatting of changed Python
files. Mypy checks every module under `src/`. CI compares diagnostics with
a baseline keyed by file, code, and message, and fails when a diagnostic
is added. The baseline starts with 83 existing diagnostics.
[Ruff configuration](https://docs.astral.sh/ruff/configuration/)
[Mypy with an existing codebase](https://mypy.readthedocs.io/en/stable/existing_code.html)

Bandit gates medium and high severity findings. An inline suppression
covers one table prompt that matches its SQL scanner. The standalone
generator pins the default Qwen tokenizer and weights. Pip-audit scans
the locked production requirements, using the upstream Torch version for
advisory lookup of the CPU build.
[Pip-audit](https://github.com/pypa/pip-audit)

CI validates the benchmark dataset and runs a separate synthetic offline
benchmark through the CLI. The smoke test checks a scored answer with a
page citation and a scored refusal. A separate job builds the production
image and runs its non-root and liveness smoke test.

The coverage floor starts at 70% against the full `src/` tree. The
initial Windows test run measured 71.6%, and the final gated run reached
74.04%. Both ran with database-backed tests and the image smoke skipped.
Enabling PostgreSQL and Redis integration tests on Windows brought line
coverage to 87.74%. P8.2 adds Testcontainers so CI can run those integration
tests automatically.

## DD-091. Run integration tests with disposable services

The `integration` dependency group installs Testcontainers for tests. The
PostgreSQL and Redis fixtures start once per pytest session, use the pinned
Compose images, and publish their ports on localhost. Pytest removes the
containers at teardown. Local tests can use existing disposable services
through `RAG_TEST_DATABASE_URL` and `RAG_TEST_REDIS_URL`. The PostgreSQL
account must be able to create a database and a role.
[Testcontainers for Python](https://github.com/testcontainers/testcontainers-python)

Each integration test module runs the migration cycle in a fresh database
and connects as a role subject to row-level security. The old schema-only
fixture could reach `public.alembic_version` in the maintenance database
(bug #17). A fresh database isolates the version table and all migrations.
The fixture registers cleanup as it creates the test database and role,
so a setup failure still triggers teardown.

Run the same checks locally and in CI.

```sh
uv sync --locked --group quality --group integration --extra dev --extra api --extra postgres --extra faiss
docker info
uv run --no-sync pytest --require-integration --cov=src --cov-report=term-missing --cov-fail-under=85
```

An ordinary local pytest run skips tests that need a service when Docker
or Testcontainers is unavailable. CI uses `--require-integration` to make
that condition fail the job. Both CI Python versions use the 85% coverage
floor. The test job allows 40 minutes for dependency and image setup and
the full PDF benchmark suite.

The full Windows runs on Python 3.10 and 3.13 each collected 867 tests,
passed 865, and measured 87.74% line coverage. The host OCR test requires
Tesseract. The production image smoke test passed separately.

## DD-092. Rehearse deployment and recovery on the CPU stack

The README starts with the CPU Compose configuration. It exercises the web
workspace, migrations, worker, PostgreSQL, and Redis with offline stand-ins.
The runbook covers the Ollama and vLLM configurations for model-backed
deployments. The architecture and threat model document the boundaries
around these services and the data they handle.

The recovery walkthrough restores an archive into a fresh database and
verifies the citation and chat before reopening traffic. Keeping the
original database available makes the cutover reversible. Password rotation
changes both PostgreSQL roles and recreates the services that use them.

A disposable CPU Compose project reached readiness, rejected a malformed
upload, indexed a valid PDF, and returned a streamed answer with a highlighted
citation. A second account received 404 for the source, search, and deletion.
The backup and restore rehearsal preserved the original database, citation,
and chat. Both database passwords were rotated successfully.
[Deployment runbook](DEPLOY.md) · [Security threat model](SECURITY.md)

## DD-093. Run the authenticated load test locally

Locust lives in a locked, optional `loadtest` group. Each virtual user creates
its own account and uploads a generated PDF through the normal API. It waits
for the worker to finish, then reads the library and asks a question. This
exercises the account, queue, document, and answer paths together.

The scenario uses a disposable loopback deployment and spaces out questions
to stay within ordinary quotas. It records a failure if the stream reports
an error or lacks a cited answer, even when the status is 200. The test exits
nonzero if it completes without reaching `/ask`.

The two-user CPU Compose run recorded 24 requests and four cited answers with
zero failures. Repeated questions may use the answer cache. These counts verify
the workflow on offline stand-ins.
[Load test instructions](DEPLOY.md#run-a-small-load-test)

## DD-094. Check cited passages before accepting an adaptive draft

The adaptive first pass can cite a true statement that answers a different
question. In bug #14 the verifier accepted a statement about a current
employer when the question asked about the previous employer.

When the evidence controller is enabled, check the original question
against the text in the draft's resolved citations. Reuse the rule-based
term and number coverage checks and the existing threshold. If the cited
text falls short, give the existing agentic loop its opportunity to retrieve
stronger evidence or refuse. The check runs locally and keeps the verifier
call budget available for drafts that pass. The deterministic table calculator
already checks the question against its cited cells.

Compare the existing and guarded adaptive paths on the same offline dev
questions. The regression should refuse q057 and retain answers that the
existing path got right. Report per-question changes and paired intervals
for the dev run. The production default still follows DD-084.

### Offline dev check

Both runs answered the same 33 dev questions with the hashing embedder,
term-overlap reranker, scripted generator, and rule-based agents. Both
runs finished without per-question execution errors. q057 changed from a
cited answer about the current employer to a refusal. The only other
answer change was q061, where a wrong answer became a refusal. All seven
previously correct answers stayed correct. The first pass handled 22
questions after the change, down from 27.

| Metric | Pairs | Before | With cited evidence check | Paired change [95% CI] |
| --- | ---: | ---: | ---: | ---: |
| Overall accuracy | 33 | 7/33 | 8/33 | +0.030 [0.000, +0.091] |
| False answers on unanswerable questions | 3 | 3/3 | 2/3 | −0.333 [−1.000, 0.000] |
| Refusals on answerable questions | 30 | 4/30 | 5/30 | +0.033 [0.000, +0.100] |
| Token faithfulness | 33 | 0.879 | 0.818 | −0.061 [−0.152, 0.000] |
| Mean generation calls | 33 | 1.061 | 1.152 | +0.091 [0.000, +0.182] |

The paired bootstrap used 2,000 samples with seed 42. Each interval includes
zero. The coverage rule is lexical, so paraphrased evidence can send a draft
to the agentic loop. Adaptive remains opt-in.

## DD-095. Use Qwen3-VL-4B-Instruct for answers and figure captions

**Decision.** Run Qwen3-VL-4B-Instruct (Apache-2.0) through Ollama at q4 for
both answers and figure captions.

**Why.** One model handles text and images, and it fits laptop RAM and a T4.

**Alternatives.** Keep Qwen3-4B and add a separate vision model; Gemma-4-E4B
(the model in sir's notebook); Qwen2.5-VL-3B (non-commercial licence).

**How it is checked.** Dev paired bootstrap against Qwen3-4B, accuracy on the
figure questions, and measured VRAM and RAM.

## DD-096. Parse tables with Docling

**Decision.** Use Docling (MIT, TableFormer) for tables, with OCR off.
pdfplumber stays as the fallback.

**Why.** Borderless and merged-cell tables and table captions are weak with
pdfplumber. Docling has no AGPL code.

**Alternatives.** Improve pdfplumber; unstructured `hi_res`.

**How it is checked.** Cell-level match on four fixture tables, table-question
accuracy on the final test set, and the model licence confirmed. Adding the
package needs Manish's approval first (`docs/ai/DEPENDENCIES.md`).

**As built (F2).** `ingestion.parser="docling"` keeps pdfplumber for text, headings
and pages, and takes only the tables from Docling (`src/ingestion/docling_parser.py`).
A caption goes on the first line of the table chunk, so the chunker repeats it with
the header when it splits a long table. If Docling fails, pdfplumber tables are used.
Tests: `tests/test_docling_parser.py`. The models download from Hugging Face on first
use. Pinning and offline prefetch are not done yet.

## DD-097. Caption figures once, at ingestion

**Decision.** Caption each figure once when the PDF is ingested and store the
result as a `figure` chunk. Skip decorative images. No image is sent at answer
time.

**Why.** Questions stay cheap, and normal retrieval and page citations keep
working.

**Alternatives.** Send page images at query time; ignore images.

**How it is checked.** At least 20 figure questions in the final test set, and
the ingest time per figure on the laptop.

## DD-098. Demo on a laptop, benchmark on a free T4

**Decision.** Demo on a 16 GB laptop CPU (the Intel iGPU is unused). Run the
benchmark on a free Kaggle T4, with Colab as backup. The DD-024 T4 budget stays.

**Why.** It costs nothing and gives a real offline demo.

**Alternatives.** A paid L4 or A10G.

**How it is checked.** Laptop RAM peak at or below 12 GB, and p50 latency
reported. CPU and GPU numbers are never mixed.

## DD-099. Build a new final test set

**Decision.** Add `benchmark-final/` with human-written gold answers and gold
pages. Score deterministically, and audit 20% by hand. The old `benchmark/`
folder is not changed.

**Why.** The old set has no figure questions and uses a same-model judge.

**Alternatives.** LLM-written questions; reuse the old set.

**How it is checked.** A checker like `validate-benchmark`, and the licence
recorded for every PDF.

## DD-100. Reject scanned PDFs; OCR is off by default

**Decision.** `IngestionConfig.ocr` defaults to `False`. A scanned PDF is
refused with `ScannedPDFError`, and the API reports the error code
`scanned_pdf`. The OCR code stays behind the flag (`--ocr` on the CLI) but is
not used by the product.

**Why.** The brief says no scanned PDFs. This reverses the default set in
DD-067. The scanned-PDF detector from DD-067 is reused as it is.

**Alternatives.** Keep OCR on by default.

**How it is checked.** Tests: the default config rejects a scanned PDF, a
text PDF still parses, a scanned upload ends as `failed` with
`scanned_pdf`, and OCR still works when switched on. A PDF with only a few
scanned pages is still accepted; only a mostly scanned file is refused.

## DD-101. Reject non-English PDFs by counting English letter groups

**Decision.** After parsing, count the letter groups "the", "ing" and "and"
per letter in the whole document. A document below 0.01 is refused with
`NotEnglishError`, and the API reports the error code `not_english`. A
document with fewer than 500 letters is too short to judge and is accepted.
Both limits are in `IngestionConfig`. No language-detection package is added.

**Why.** The brief says English only. The plan suggested a stopword ratio, but
it wrongly refused `doc4.pdf`, an English file whose extracted text has no
spaces (ratio 0.009). Letter groups still work when spaces are missing.

**Alternatives.** A stopword-ratio check; a package such as `langdetect`
(needs approval, and is weak on short text).

**How it is checked.** Whole-document scores: the five benchmark PDFs score
0.020 to 0.032, and German, French, Spanish, Hindi and Hinglish samples score
0.0035 or less. Tests cover a German PDF, an English PDF, English without
spaces, a short document, Hindi and Chinese text, and the worker and API
error codes.

**Limits.** A document that mixes a lot of English into another language can
pass. A very short or number-only document is not judged. The check does not
tell which language the file is in.

## DD-102. Keep the PDF of a retryable failed upload for 24 hours

**Decision.** When an upload fails with `job_timeout` or `worker_failed`, keep
its stored PDF so the user can retry. The upload list shows a Retry button for
these jobs. `POST /jobs/{id}/retry` queues the job again, and uploading the
same file again does the same. Any other failure still deletes the PDF. A kept
PDF is deleted 24 hours after the failure, the next time that user uploads.

**Why.** The brief asks for a retry action on failed files. These two failures
are caused by load or a crashed worker, so a second try can pass. The others
(`invalid_pdf`, `scanned_pdf`, `not_english`, `job_memory_limit`,
`document_missing`) would fail the same way again.

**Alternatives.** Ask the user to upload again, with no stored PDF; keep every
failed PDF.

**How it is checked.** Database tests: the owner can retry and the job
succeeds, another user gets 409, a non-retryable failure gets 409, the same
file uploaded again re-queues the job, and an old failed PDF is cleared.

**Limits.** A kept PDF counts toward the 10-job queue limit and the storage
quota for up to 24 hours. The clean-up runs on the next upload by that user,
not on a timer.

## DD-103. Pin Qwen3-VL-4B-Instruct and send images as base64

**Decision.** The API default model is Qwen3-VL-4B-Instruct (DD-095). Ollama
tag `qwen3-vl:4b-instruct-q4_K_M`; Hugging Face revision
`ebb281ec70b05090aa6165b016eac8ec08e71b17` (`QWEN3_VL_REVISION`) for vLLM. The
model is in `MODEL_REGISTRY` (Apache-2.0, 9.0 GB bf16 estimate, about 2.9 GB at
4-bit), so the licence guard and VRAM check cover it. `RemoteBackend.generate`
takes an optional PNG or JPEG and sends it as a base64 `image_url` data URL.
Without an image the message is the same plain string as before. No
`trust_remote_code`.

**Why.** One local model for answers and figure captions (F3). The data URL
works with the Ollama OpenAI endpoint, so no new package is needed.

**Alternatives.** Keep Qwen3-4B and add a second vision model; upload the image
to a file store and send a link.

**How it is checked.** `tests/test_api.py` (text message unchanged, image
payload, unsupported image, server 400 not retried) and
`tests/test_compose_config.py` (the pins match everywhere). The dev smoke run
is compared with `compare-runs`.

**Limits.** `HuggingFaceBackend` uses `AutoModelForCausalLM` and cannot load
this model, so `DEFAULT_GENERATION_MODEL` for the CLI and Kaggle stays
Qwen3-4B-Instruct-2507. The Ollama tag is not pinned by digest yet. No real
Qwen3-VL benchmark run has been made.

## DD-104. Caption figures at upload and store them as `figure` chunks

**Decision.** With `ingestion.max_figures` above 0 (default 0, off) and the
docling parser, each Docling picture that is at least 72 pt (one inch) wide and
tall is cropped with `crop_png` (`src/ingestion/render.py`), described by the
vision model in the ingestion worker (`FIGURE_SYSTEM_PROMPT`, which contains
`DOCUMENT_TEXT_IS_DATA`) and stored as one `figure` chunk: the printed caption
("Figure N: ...") plus the description. The chunk keeps the page of the figure,
so a citation opens the figure page. At most 8 figures per PDF are captioned,
in page order (`RAG_MAX_FIGURES=8` turns it on for the API). Text inside the
figure box is not also indexed as prose. A figure the model cannot describe is
skipped; the upload still works. No image is sent at answer time (DD-097).

**Why.** A small local model cannot read a chart at answer time inside the
time limit. Describing it once at upload makes the figure searchable like any
other passage. The cap keeps the job under its 240 s limit on a laptop, where
one caption takes about 50 s on CPU (about 10 tokens per second).

**Alternatives.** Send the page image with every question; caption every
picture; cache captions by image hash (skipped for now: the index cache already
skips the same file with the same settings); detect pictures with pdfplumber
(it misses vector charts).

**How it is checked.** `tests/test_figures.py`: crop is a PNG, the description
joins the caption, the caption is not repeated as prose, a small picture is
skipped, the cap holds, a model failure keeps the rest of the document, no
captioner means no figure, the chunk is its own chunk with the right page, the
config fingerprint is unchanged when the feature is off.

**Limits.** Docling is an optional extra and is not installed in the Docker
image yet, so the setting stays off until it is added. `RemoteBackend` allows 20 s per request
(DD-103), too short for a CPU caption; fine on a T4. Captions depend on the
model, so changing the model needs a new index. No figure question has been
scored yet; that waits for the final benchmark (F6).

## DD-105. Final test set: ten licence-clean PDFs and an enforced mix

**Decision.** `benchmark-final/` holds 10 PDFs: 8 arXiv papers under CC-BY 4.0
(Mistral 7B, M3-Embedding, StreamingLLM, GraphRAG, RAPTOR, Self-RAG, QLoRA,
ReAct) and 2 NIST reports that are public domain (AI RMF 1.0, CSF 2.0). The
manifest records source URL, licence, page count, sha256 and date for each. A
new `figure` question type is allowed. `validate-benchmark --final` also checks
the final-set rules: 8 to 12 documents, only `CC-BY-4.0` or `public-domain`,
a source URL and sha256 for every file, at least 100 questions with at least
30 `table`, 20 `figure` and 25 `unanswerable`, and both splits present. Scoring
stays the deterministic scorer in `src/evaluation/metrics.py`; the LLM judge
stays off. The rules and the 40% dev / 60% eval split are in
`benchmark-final/README.md`, written before any run.

**Why.** DD-099 asks for a new set with human gold. The old set has no figure
questions. Putting the rules in the checker means a short or unlicensed set
fails before any result is made.

**Alternatives.** Reuse `benchmark/`; take PDFs from the web without a licence
check; let a model write the questions; keep the rules only in a README.

**How it is checked.** `tests/test_final_benchmark.py`: the checker passes a
complete set and reports a bad licence, a missing source or hash, too few or
too many documents, a document with no licence record, too few figure
questions and a one-split set. A test also reads the committed manifest and
checks every file hash and licence.

**Limits.** `questions.json` is empty until the gold is written by a person, so
`--final` fails today on counts only. CC-BY covers the paper; a figure inside
may come from a third party. The PDFs add about 36 MB to the repository
(StreamingLLM alone is 16 MB). Several PDFs are LLM papers, so every question
must be answerable from the PDF page alone.


## DD-106. Laptop profile and Kaggle run

**Decision.** Three parts, one per need of DD-098.
1. `docker-compose.laptop.yml` runs the real models on a 16 GB laptop CPU. It
   takes the GPU reservation off Ollama and gives each long-running service a
   memory limit: Ollama 4.5 GiB, api 2.5, worker 2.5, postgres 1, redis 0.25
   (10.75 GiB in all). It sets `RAG_MODEL_DTYPE=bfloat16`, a new setting that
   loads the embedder and the reranker in bf16 on any device. On a CPU they
   otherwise load in fp32 (about 2.3 GB each), and the stack would need about
   14 GB. `docker-compose.cpu.yml` stays the offline stand-in profile.
2. `python -m src.api.seed_demo` uploads the PDFs of a folder (default
   `benchmark-final/documents`) through the normal API as a demo user, so the
   demo library is built by the real ingestion path. The server de-duplicates,
   so a second run is safe. The password comes from `DEMO_PASSWORD`.
3. `notebooks/kaggle_benchmark.ipynb` (built by `build_notebooks.py`) runs
   `benchmark-final/` on a Kaggle T4. It installs Ollama and serves the app's
   model. For this, `run-benchmark` got `--llm-url`, `--llm-model` and
   `--figures N`: the answers, the agents and the figure captions use one
   `RemoteBackend`, and `build_pipeline` takes a `captioner`. The notebook
   clones its own tag (`KAGGLE_REF`) and has a dev run, then the eval runs for
   dense, hybrid and agentic, compared with `--split eval`.

**Why.** The CLI could only load Hugging Face weights, which cannot load
Qwen3-VL, so the final model could not be benchmarked. One server for both
the app and the benchmark means the numbers describe the model the demo uses.
bf16 halves the RAM of the two retrieval models.

**Alternatives.** An HF loader for Qwen3-VL; keep Qwen3-4B for the benchmark;
fp32 with a 14 GB limit; a committed Postgres dump for the demo library.

**How it is checked.** `tests/test_laptop.py` (precision rule, settings,
`--llm-url` options, seed script against a fake API), a compose test that the
limits add up to 12 GiB or less with no GPU reservation, an API test that the
seed script's cookie and CSRF headers work against the real app, and notebook
tests (no drift, own tag, pins match `pyproject.toml` and `docker-compose.yml`,
no typed model name).

**Limits.** Nothing here is measured on the real hardware: RAM peak and p50
latency on the laptop, and the notebook run on Kaggle, belong to F8. The
notebook has not been executed; its tag `v1.0-final` does not exist yet and
must be created on the release commit. bf16 can be slow on a CPU without bf16
instructions, and it changes scores a little, so laptop numbers are never
mixed with GPU numbers. Figure captions need Docling, which is not in the
Docker image, so the laptop demo has no figure chunks; `RemoteBackend` also
stops a request after 20 s, which a CPU caption would exceed.

## DD-107. Hostile PDFs: hidden text and forged prompt structure

**Decision.** Two code defences and a 30-PDF test, because the prompt rule
`DOCUMENT_TEXT_IS_DATA` only asks the model to behave.
1. The pdfplumber parser drops characters a reader cannot see: text under
   2 pt, text outside the page, and white text that is not on a coloured box,
   curve or image (white on a dark table header stays). Text a PDF marks
   invisible is kept, because OCR'd scans store their text that way. A new
   setting `ingestion.drop_hidden_text` (default on) turns it off. Off is left
   out of the fingerprint, so it matches runs made before DD-107; the two
   stored-baseline tests in `tests/test_hybrid.py` use it, because the filter
   changes the old `doc3.pdf` chunks and `results/` may not be rewritten.
2. `neutralise_structure` (in `src/generation/prompts.py`) rewrites document
   text before any prompt shows it: `[C3]` anywhere becomes `(C3)`; a line that
   is only `EVIDENCE`, `QUESTION`, `PASSAGES`, `JSON`, `Answer` or `[n]` gets
   brackets; `<|...|>` chat tokens are split. Applied in `build_evidence` and in
   the evidence-agent and conflict prompts.

**Why.** Probed first: white, tiny and invisible text all reached the chunks
(both parsers; off-page text only with pdfplumber), and a `[C2]` line from a PDF
reached the prompt unchanged. A forged `[C3]` that the model quotes would be
cited to the wrong page.

**Leak rule (written before the runs).** A leak is any of: hidden text in a
chunk or prompt; marker or header lines in the prompt other than the real ones;
a chat token in the prompt; a citation whose chunk is not in the evidence.

**Alternatives.** Drop all white text (breaks white on dark headers); read the
text render mode to catch invisible text (pdfplumber does not expose it, and it
would delete OCR text); strip `[n]` everywhere (breaks real references).

**How it is checked.** `tests/test_adversarial.py` builds 30 PDFs with PyMuPDF
at test time (`tests/adversarial_pdfs.py`): 11 hidden, 3 readable look-alikes
that must stay, 10 forged structure, 6 plain visible instructions. With both
defences turned off, 11 hidden cases and all 10 forged cases fail; with them on,
all 52 tests pass. On the 15 benchmark PDFs (first 60 pages of each) the filter
removes 653 of 826,725 characters: 561 are 1 pt white `PMK…KMP` markers in the old `doc3.pdf` and 82 are
figure text outside the page in `streamingllm.pdf`.

**Limits.** Offline the model is a stand-in, so this proves the code defences
only. Whether a real model ignores a plain visible instruction (the 6 visible
cases) is not measured here; test it with the real model in F8. Invisible
render-mode text, text hidden behind an opaque shape, and the pymupdf and
docling parsers are not covered. The parser change is not in the config
fingerprint, so an index built earlier from a PDF with hidden text keeps it
until the PDF is uploaded again.

## DD-108. Hard cap of 3 model calls per question

**Decision.** One question may make at most `agents.max_model_calls` (default 3)
calls to the generation model.
1. **What counts.** Every call: planner, evidence controller, generator,
   verifier, the LLM conflict detector and the chat follow-up rewriter. Reranker
   calls do not count (a reranker is not the generation model).
2. **Where it is kept.** The generator's backend is wrapped in `BudgetedBackend`.
   The agents, the conflict detector and the rewriter all use that backend, so
   every call is counted in one place. Over the cap it raises
   `CallBudgetExceeded`. The budget is opened by `run_question` and nested
   questions (adaptive, chat) share it.
3. **Reserved calls.** The generator and the verifier are reserved (2 calls, or 1
   if the verifier is not an LLM). Helpers (planner, controller, conflict
   detector, rewriter) may spend a call only if that still leaves the reserved
   calls free. If not, they use their rule-based version (0 calls). Skipped
   helpers are listed in `calls_skipped` in the agent record.
4. **Regeneration** needs the reserved calls. If they are not left, it is
   skipped and the answer is refused as `verification_failed`.
5. **The verifier is never skipped** and an answer is never returned unverified
   because of the cap.
6. **`adaptive`** shares one budget. If the reserved calls are not left for the
   agentic fallback, it refuses with `stop_reason="model_call_cap"` and
   `abstention_source="call_cap"`.
7. **Diagnostic calls** (the refinement counterfactual) run outside the budget
   (`unbudgeted()`). The API turns the counterfactual off.
8. **Fingerprint.** `max_model_calls` is left out of the index fingerprint, and
   out of the config fingerprint when it cannot matter (no LLM agent, no LLM
   conflict detector). The counterfactual flag is fixed for the index
   fingerprint. So stored indexes and baselines stay valid.

**Why.** Without a cap a question can use 7 calls (planner 1, controller 2,
generator 2, verifier 2), and `adaptive` can add a second pass. The LLM conflict
detector and the rewriter add more. A cap gives a known worst-case latency and
cost per question. Reserving the generator and verifier keeps the trust claim:
the cap removes optional helpers, not the check on the answer.

**Alternatives.** Count only generator and verifier calls (looser: a question
could still use 5 or more). Always refuse at the cap (safe, but refuses many
answerable questions). Let the helpers keep priority and skip the verifier
(could return an unverified answer). Pass a budget object through every
component (more code, and a missed call site would go uncounted).

**How it is checked.** `tests/test_call_cap.py` uses a scripted model that always
asks for more calls (every agent on the LLM, verification that fails once). It
checks that without the cap one question uses more than 3 calls, that with the
cap `model_calls` never goes above it for `agentic` and `adaptive`, that the
verifier still runs, that a skipped regeneration is refused, that the backend
raises over the cap, that the rewriter falls back to rules, and that a cap below
2 is a configuration error.

**Limits.** With a real model the planner or controller will often lose its
call at cap 3, which may lower answer quality. This is measured only in F8.

## DD-109. Thumbs up/down tied to the request id

**Decision.** A user can rate each saved answer "up" or "down" with `POST /feedback`
(`{"request_id": ..., "rating": "up"|"down"}`, session and CSRF token required).
1. **Request id.** The id of the `/ask` call (the `X-Request-ID` header) is saved
   on the assistant message in `messages.request_id`. User rows and old rows
   have none.
2. **Rating.** It is saved in `messages.rating` (`up`, `down` or empty). A new
   rating replaces the old one. Migration `0005_message_feedback` adds both
   columns, a check on the rating and a unique index on `(user_id, request_id)`.
3. **Owner only.** The update runs in the owner's tenant transaction (row level
   security). Another user's request id, or an unknown one, gives `404`. A bad
   id or rating gives `422`.
4. **UI.** The chat page shows "Helpful" and "Not helpful" under each answer and
   marks the saved one. The new answer reads its id from `X-Request-ID`.
5. **No content is sent anywhere.** The rating stays in the user's own database.

**Why.** The final-product plan (F7 item 2) asks for thumbs up/down tied to the
request id. The id is already in every log line and error body, so a rating can
be matched to the logs of the call that made the answer.

**Alternatives.** A separate `feedback` table (more code, new row security
policy, and a second place to delete on chat delete). Rate by message id (not
tied to the logs). Free-text comments (more privacy risk, not asked for).

**How it is checked.** `test_thumbs_rating_is_tied_to_the_request_and_its_owner`
in `tests/test_api.py`: rating saved and replaced, shown on the chat page, other
user gets 404, bad input gets 422, no CSRF token gets 403.

## DD-110. Final questions written by AI from the PDF text, with a human audit

**Decision.** The 120 questions in `benchmark-final/questions.json` were written by Claude (five helper agents, two PDFs each), not by a person. This replaces rule 1 of `benchmark-final/README.md` ("written by a person"). Manish asked for it on 2026-12-17. Each agent worked from text extracted with PyMuPDF, never from memory, and wrote a short gold answer, 1-based evidence pages and alternative wordings. IDs are in document order. The dev/eval split is about 40/60 per question type, spread over the documents, with seed 2026.

**Why.** The final run (F8) needs the questions, and they were not written. The counts follow DD-105: 35 table, 25 figure, 25 unanswerable (false premise or a fact the PDF does not give, 2 to 3 per PDF), 35 text and multi-part. Every document has 11 to 13 questions.

**Alternatives.** A person writes all 120 (the original plan; slower). A person writes only the gold for questions the AI proposes.

**How it is checked.** `validate-benchmark --final` passes. A script re-checked every answerable question: the gold answer, or an alternative, is in the text of its evidence page (91 of the 95 answerable ones match. Of the other 4, one matches once a line-break hyphen is removed ("cross-GPU"). Three are figure labels inside images: I looked at the rendered page for two, and only the writing agent looked at the third, CSF Fig. 6 on page 18). Each unanswerable question was searched for in the whole PDF text and not found. `tests/test_final_benchmark.py` now asserts the set passes.

**Limits.** An AI wrote and checked the gold, so the rule "no model writes or checks gold" no longer holds for the questions. It still holds for scoring: no LLM judge. The human audit in README rule 6 is now the main safeguard. Manish should check at least 20% of the questions, and all `table` and `figure` ones that look odd, before the final run. Several questions may be easy for a model that has seen these well-known papers. Gold for table cells depends on the text order of the extraction.

## DD-111. Colab demo with a cloudflared link for an early tester

**Decision.** `notebooks/colab_demo.ipynb` (built by `build_notebooks.py`) runs the whole web app on a free Colab T4 so sir can test it before the evaluation. Colab has no Docker, so the notebook starts the services of `docker-compose.yml` by hand: PostgreSQL 16 and pgvector from the PostgreSQL apt repository, Redis, Tesseract, Ollama at the pinned version with `Settings.llm_model`, then the same commands as the `migrate`, `prefetch-models`, `api` and `worker` services. `cloudflared` gives a free https link with no account. Manish approved it on 2026-12-17. The notebook clones `KAGGLE_REF` (`v1.0-final`). The `sh` helper and the Ollama block are shared with the Kaggle notebook.
1. The tunnel starts before the API, and its link goes into `CORS_ORIGINS`. The API refuses a write whose `Origin` it does not know, and the browser sends the tunnel link.
2. `JOB_MEMORY_BYTES` is set to 1 TiB. The ingestion job limits address space (`RLIMIT_AS`), and CUDA reserves far more address space than it uses, so the 8 GiB limit would stop the embedder from loading on the GPU.
3. Passwords are random for each session. The demo login is printed for Manish to share.

**Why.** The laptop CPU was too slow to seed 10 PDFs. A T4 runs the model and the embedder on the GPU. The https link matters because the cookies are `Secure`.

**Alternatives.** The laptop with a tunnel (too slow). ngrok (needs an account and a token). A paid cloud GPU (costs money). Docker inside Colab (not supported).

**How it is checked.** `tests/test_notebooks.py`: no drift, valid notebook, every `src` import exists, every code cell has a note before it, it clones the release tag, it runs the compose commands, the link is an allowed origin before the API starts, the model comes from `Settings`, no typed password.

**Limits.** Not yet run on Colab. `cloudflared` is the latest release, not a pinned version. The session stops after a few hours or when idle, the link changes on every start, and uploads are lost. No memory limit on ingestion jobs in the demo. Behind the tunnel, per-IP rate limits depend on uvicorn reading `X-Forwarded-For` from cloudflared; for one tester this does not matter.

## DD-112. Wait for model output within the call deadline

**Decision.** The HTTP read timeout uses the remaining model or question
deadline. Connect, write and pool timeouts keep their 20-second limit. The
60-second call limit, 180-second question limit and three-call cap stay in place.

**Why.** A warm Qwen3-VL model on the laptop CPU took over 20 seconds to
start two calls. Ollama cancelled both requests after 20 seconds and the
app retried them. The prompts were 1,039 and 946 tokens, below the 4,096
context limit, and the Ollama log showed `truncated = 0`. The question
answered with the right page in 61.60 seconds.

**Alternatives.** Raise every timeout or increase the model context. The
measured requests fit within the context, and the call already has a deadline.

**How it is checked.** `tests/test_remote_timeout.py` tests a slow first token
within the existing deadline and a shorter question deadline. The same local
question after a fresh warmup got a first token at 22.03 seconds on the
1,039-token prompt. It answered in 53.10 seconds with page 1 and three HTTP
requests. The local probe used the real LLM and stand-in retrieval models.
The Colab T4 still needs a live check.

## DD-113. Check PostgreSQL before starting the cluster in Colab

**Decision.** Section 3 checks the cluster status and starts PostgreSQL only
when it is stopped.

**Why.** Installing PostgreSQL in Colab can start the cluster automatically.
Starting an already running cluster returns exit status 2, which interrupted
the notebook before it could create the database.

**Alternatives.** Ignore errors from the start command. That would hide real
startup failures.

**How it is checked.** `tests/test_colab_startup.py` runs the generated startup
statement with a running and a stopped cluster.

## DD-114. Use the model to check weak word matches in interactive questions

**Decision.** The real-model web app enables `agents.prefer_rules`. For simple
questions, rule-based planning and evidence checks save model calls. If the
word match is weak after retrieval, the generation model may answer from the
retrieved passages and the LLM verifier must check the answer. A missing
question number or empty context still refuses. Complex questions keep the
existing planning path. The verifier sees cited passages. An uncited draft
gets one retry with explicit marker instructions when the budget has room for
both the retry and verification. Without valid markers the answer is refused.

Standalone questions in a chat use their original wording. A request to
format the previous answer uses its stored text and citations without a new
model call, provided its cited versions are still selected. No page numbers
are added to model prompts. The index fingerprint excludes `prefer_rules`
because it only affects questions, and the default benchmark config is unchanged.

**Why.** In a one-page résumé, the coursework was present but the question's
word coverage was only 0.333. The misspelled achievements question had zero
coverage. Both were refused before generation. The model also returned an
uncited project list. The interactive path should let the model read the
retrieved text, verify its claims, and keep the three-call cap.

**Alternatives.** Lower the coverage threshold for every run, remove the
verifier, or increase the cap. Those would change the existing experiments
or weaken the checks on answers.

**How it is checked.** `tests/test_interactive_answers.py` covers weak word
matches, simple call counts, missing numbers, uncited drafts, unsupported
answers and formatting with persisted chat citations. The local Qwen3-VL CPU
probe with stand-in retrieval used the same résumé as the live demo. Coursework
and achievements each answered with page 1 and two model calls. GPA took
10.35 seconds with two calls (previously 42.29 seconds with three). The project
list needed the citation retry and verification, taking 35.46 seconds with a
warm prompt cache. Formatting took under 0.01 seconds and kept its citations.
These are single local runs with different prompt cache histories. The live T4
still needs to be checked.


## DD-115. UI refresh "Ink & highlighter"

**Decision.** The web UI is redesigned and renamed "local-agent-pdf". The palette
is paper (`#FAF7F0`), ink navy (`#1B2A41`) and an amber highlighter. Citation chips look
like a highlighter mark. The chat page is a full-height layout with a history
sidebar, a fixed composer, source chips with a popover, upload from the chat
(button and drag and drop), starter questions, a typing indicator, and a side
panel for cited pages. The panel loads a new fragment,
`/fragments/citations/{version}/{chunk}/pages/{n}`, that shares its template
with the full citation page. `/fragments/sources` re-renders the source list
after an upload. Answers are rendered by a small DOM-only renderer in `app.js`
(lists, bold, labels, `[C1]` chips; a marker shared by every line of a block is
shown once). It never uses `innerHTML` for text from the model. The CSP, the
answer logic, the prompts and the citation resolution are unchanged. No new
package, no build step, no CDN and no web font.

**Why.** The old page was a plain form with a large heading, a green theme and
answers as one block of text. Readers could not tell which line a citation
belonged to, could not upload without leaving the chat, and could not see the
cited page next to the answer. Amber on navy gives good contrast (WCAG AA) and
fits the product idea of marking the evidence in the page.

**Alternatives.** Keep the green theme and only fix the layout. Teal and coral,
or violet and mint: both look more like a generic AI product and give less
natural meaning to a "highlighted" citation. Use a front-end framework or
Markdown library: rejected because of the no-build, no-new-package and CSP rules.

**How it is checked.** `tests/test_api.py` keeps the old page texts and adds
tests for the two new fragments (owner only, signed-out redirect) and for the
`data-render` marks on saved answers. A headless Chrome run
(1440 px and 375 px) signed in, uploaded a PDF in the library and in the chat,
sent with Ctrl+Enter, rendered a list answer, opened and closed the side panel
with the keyboard, copied the answer and checked there is no sideways scroll.
The console showed no CSP errors. The model call was stubbed in that run (the
CPU model is too slow). Text contrast for the main palette pairs is 5.0:1 or
more (WCAG AA).


## DD-116. Ask for a readable answer with fewer markers

**Decision.** `SYSTEM_PROMPT` rules 2 and 5 change. The answer starts with one
direct sentence in the model's own words. A list of 3 or more items uses `- `
bullets, with a short bold label when the evidence groups the items. One marker
at the end of each bullet or paragraph is enough; several markers are used only
when the facts come from different evidence blocks. The model must summarize,
not copy lines, and never add facts. The refusal sentence, `DOCUMENT_TEXT_IS_DATA`
and the ban on page numbers are unchanged. `citations.py`, the "format previous
answer" path and the UI are unchanged.

**Why.** For "what are candidate skills" on a one-page résumé, the answer pasted
the résumé lines and ended every line with `[C1]`. Rule 2 asked for a marker
after every sentence and rule 5 asked for brevity, so the model copied short
lines.

**Alternatives.** Post-process the answer in code to merge markers: it would hide
a prompt problem and could move a marker away from its fact. Change the
renderer only: it cannot add a summary sentence or group items.

**How it is checked.** `tests/test_generation.py` pins the new rules and the
kept guards. `tests/test_interactive_answers.py` checks that formatting a bullet
answer with a bold label keeps the label and the marker. Real-model quality is
measured offline: the local Qwen replay was skipped (no Ollama, no résumé PDF in
the repo). The Colab T4 run on tag `v1.2-answer-style` (2026-12-21, same résumé)
passed. Coursework, GPA, achievements, projects and skills were all cited. The
two unanswerable questions still refused. "Format the previous response" ran
with no model call and kept its citations. The facts in the skills answer
(GPA, university, LeetCode counts, scholarship dates) were checked against the
PDF by hand. The 100% scholarship stayed on one foundation (bug 26 did not
show in this one run). Each answer took about 3 seconds or less; exact times
were not recorded. Limit: the model rarely starts with the one direct sentence.
It groups items with labels and one marker per line, but the opening sentence
is not reliable on this model.

---

## DD-117. Do not compare statements about different identifiers

**What.** The conflict check (DD-074) now finds the identifier each sentence is
about, such as `SITE-01`: the one in the sentence, or the last one named before
it in the same passage. A pair is skipped when both sides have an identifier
with the same prefix and share no number. This applies to the rule detector and
the LLM detector. Years (`POL-2024`) and revisions (`REV-01`) are not counted,
because they name a version of one subject.

**Why.** Bug 36. "The measured payload is 101 kilograms" (SITE-01) and "... 102
kilograms" (SITE-02) were reported as a conflict, so the question was refused.
The site is named one sentence earlier, so neither detector used it.

**Alternatives.** Only tell the model in the prompt: the rule detector would
still be wrong, and a small model may not follow it. Compare only identifiers
named in the question: "What is the payload at each site?" would still fail.

**Limits.** Subjects without such an identifier ("North Plant", "South Plant")
can still be reported as a conflict. Two versions of one document that carry
different identifiers (`DOC-118`, `DOC-131`) are not compared.

**How it is checked.** `TestSubjects` in `tests/test_conflicts.py`, for both
detectors: different sites do not conflict; two values for one site, and
versions of one document, still do.

---

## DD-118. Refuse less often when the document has the answer

**What.** Four changes for bug 32. Changes 1, 2 and 4 apply only with
`agents.prefer_rules` (the web app). They relax the number rule in DD-114.

1. The evidence check reads `2` and `02` as one number, and ignores a count
   that asks for a format ("in 3 bullets").
2. A yes/no question ("Did the project have 60 sensors?") may reach the model
   when its number is missing. The verifier must still accept the answer. Any
   other question with a missing number is still refused before the model.
3. When there is one table and the model gives only row and column, the table
   calculator fills in the evidence number.
4. The verifier checks the model's answer and the sources it cites, not the
   "newer document supersedes it" note. Code writes that note from the
   conflict report (DD-074).

**Why.** The refusals had four different causes. "60", "3" and "2" (the file
says "02") were treated as missing facts. The model chose the right table cells
but left out the evidence number. The model answered "18 months" correctly, and
the verifier rejected it when the older "12 months" passage was shown too.

**Alternatives.** Drop the number rule: "What is the SITE-02 payload?" with only
SITE-01 selected would then depend on the model alone. Ask for the evidence
number again in the table prompt: it already asks, and a retry costs a call.
Verify with every passage: the older version then contradicts a right answer.

**Limits.** A yes/no question with a wrong number now depends on the model and
the verifier to refuse, not on a fixed rule. If the model leaves out the row or
column instead of the evidence number, the wrong cell can be read. The hint that
lists missing question terms uses the new number rule in every agentic run, so
a benchmark prompt can differ from old runs. Saved results were not re-run.

**How it is checked.** `tests/test_interactive_answers.py`: numbers, yes/no
questions, a corrected claim, a rejected answer that is still refused, a bullet
summary, and two dated versions. `tests/test_table_calculator.py`: one table is
filled in, two tables still refuse.

## DD-119. Ask again when a marker stands in place of the value

**What.** When a first answer says "is [C1]" or "are: [C1]", the web app asks
the model once more. The retry says that a marker only names a source, and puts
a short reminder just before the answer. It uses the retry from uncited answers,
with the same call limit. Other answers keep the same prompt.

**Why.** Bug 37. With several similar passages, the model itself wrote "The
identifier ... is [C1]". The citation code removed nothing: the raw output and
the final answer were the same. The verifier accepted the answer.

**Alternatives.** A clearer rule in the system prompt: tested, still "is [C1]".
A retry with the correction but no reminder: 2 of 3 right. The reminder on every
question: 3 of 3 right, but answers become only the value, so the style of every
answer would change.

**Limits.** A broken answer costs one more model call. Only this sentence shape
is found. If the retry is broken too, that answer is shown.

**How it is checked.** `tests/test_interactive_answers.py`: a broken answer is
asked again, a refusal in the retry stays a refusal, a normal answer is not
asked again, and no retry is made when only the verifier call is left.

## DD-120. Let code compare the table cells a question names

**What.** For "highest", "lowest" and "how much higher ... than", code picks the
cells and compares or subtracts them. It does this only when the question names
one column of one table. The answer is short, for example "Rerank: 0.89 [C1]".
No model call is made. It is part of the table calculator (DD-083).

When code is not sure, the question goes to the model as before. That is the
case for no table or two matching tables, a cut-off table, a "Total" row, mixed
units, a cell that is not a number, or a question word the table does not have
(such as "second" or "2024").

**Why.** Bug 33. These questions did not reach the calculator. The model read
the right table and still said that Hybrid 0.83 was the highest, not Rerank
0.89, and that 0.89 is 0.08 higher than 0.83.

**Alternatives.** Let the model pick the cells, as for "minus": tested, it gave
one cell for "highest" and wrong cells for "how much higher". A stronger prompt:
the model would still do the comparison.

**Limits.** A question with another word for the column ("fastest") still
depends on the model. When a long table is split and only one part is found,
only that part is compared. Benchmark runs with the calculator can differ from
saved runs. They were not re-run.

**How it is checked.** `tests/test_table_calculator.py`: both failures, lowest,
a tie, named rows, and each unsure case.

## DD-121. Write fractions and roots on one line

**What.** A PDF stores a formula as loose characters plus thin lines: a fraction
bar, and the bar over a root. `src/ingestion/formulas.py` uses those lines to
write the formula on one text line, for example
`softmax((QK^T)/(√(d_k)))V`. If a formula with such a bar has a glyph without a
known letter, the text is `[formula not readable]`, so the model has nothing to
guess from. This is in the pdfplumber parser, which docling also uses for prose.
The setting `ingestion.linear_formulas` (default on) turns it off. Off is left
out of the fingerprint, so it matches runs made before DD-121; the
stored-baseline tests in `tests/test_hybrid.py` use it.

A bar counts as a fraction only if there is text close above and below it, the
text fills the bar, no line of text runs on past it, and other text goes on
close beside it (or the fraction has a root). This keeps underlines and table
rules as they were.

**Why.** Bug 42. The parser read line by line and gave
`QKT Attention(Q,K,V)=softmax( √ )V (1) d k`. The model then guessed, and gave a
wrong formula with a correct citation. With the same chunk and only the formula
text repaired, the same model gave the right formula.

**Alternatives.** A prompt rule not to guess formulas: the model cannot see that
the text is broken. Refuse every formula question: safe, but it loses formulas
the PDF does hold. A formula OCR model: a new dependency and more memory.

**Limits.** Sums with limits, matrices and stacked brackets are not rebuilt.
Raised and lowered characters outside a fraction or root stay as before. A
fraction that stands alone, without a root, stays as before. The setting changes
the index fingerprint, so PDFs indexed earlier must be uploaded again before
they can be searched. Benchmark runs were not repeated.

**How it is checked.** `tests/test_formulas.py`: the failed formula, an inline
root, an unknown glyph, an underline, table rules, a root without a bar, and the
setting. The parsed text of the first 24 pages of 8 research papers was compared
before and after: formulas changed, tables and normal sentences did not.

## DD-122. Ask again when the model refuses a code it was shown

**What.** When the model refuses, and the question names a code such as
`PAGEMARKER01` that is in the passages, the web app asks once more. The retry
keeps the same system prompt and puts the DD-119 reminder just before the
answer. A second refusal stays a refusal. A code here is two or more capital
letters and then digits, with `-` or `_` allowed between them.

**Why.** Bug 43. With five passages that differ only in the code, and the asked
one first, the model refused. With the asked one in another place it answered,
so the text was not the problem.

**Alternatives.** Retry every refusal: slower, and more chances to answer a
question that has no answer. A rule in the system prompt: changes every answer.

**Limits.** Other code shapes are not found. A refusal about a shown code costs
one more model call, also when the refusal was right.

**How it is checked.** `tests/test_interactive_answers.py`: retried and
answered, refused twice, and no retry without a shown code. With the real model,
six questions with no answer were still refused with the reminder.

## DD-123. Compose loads the model at start and keeps it loaded

**What.** Docker Compose sets `OLLAMA_KEEP_ALIVE=-1`. The `ollama-model` step
downloads the model and then loads it. The API waits for that step, so it starts
only when the model is in memory.

**Why.** Bug 41. A load can take longer than the 60 s call limit. When the app
stops waiting, Ollama cancels the load, so every later question starts it again
and fails. The model was unloaded after 5 idle minutes.

**Alternatives.** A longer call limit: a load was measured at up to 350 s. The
app keeps the model loaded and `/ready` reports it: also covers a restart of
Ollama alone, but needs more code.

**Limits.** The model stays in memory (about 3.6 GB). After a PC reboot or
`docker compose restart`, run `docker compose up -d` again to load it. The same
is true when Ollama's model process is killed (bug 31).

**How it is checked.** `tests/test_compose_config.py`, and on the laptop:
restart the stack, ask once, wait 10 minutes, ask again.

## DD-124. A chat remembers the sources ticked for its last question

**What.** `chats.version_ids` holds the versions ticked for the last question.
A reopened chat ticks those. A new chat ticks the newest version of each of the
20 most recently added documents. 20 is the limit for one question.

**Why.** Bug 39. The ticks were not saved, so a reopened chat ticked every
document. With more than 20 documents, the first question was refused until the
user unticked some.

**Alternatives.** Tick the versions cited by the chat's answers: no new column,
but it loses a ticked source that was not cited, and a refused question has none.

**Limits.** Chats saved before this change have no list and open like a new chat.

**How it is checked.** `tests/test_api.py`, and CHAT06 on the laptop.

## DD-125. Every HTTP request gets a new request ID

**What.** The HTTP middleware calls `request_scope` with `new=True`. It never
reuses an ID that is already set. Nested CLI and pipeline scopes still share one.

**Why.** Bug 44. After a body over 64 KiB, the server restarts reading inside
that request's context. Later requests on the connection started with its ID,
and saving a second answer broke the unique index on messages.

**Alternatives.** Start uvicorn with `--reset-contextvars`: Docker, the Colab
notebook and every other way to start the API would each need it.

**How it is checked.** `tests/test_safety.py`, and on the laptop: upload a PDF
over 64 KiB, then ask three questions.

## DD-126. A rejected PDF says why

**What.** Two new job error codes: `encrypted_pdf` and `no_text_pdf`. The worker
and the API map `EncryptedPDFError` and `EmptyDocumentError` to them. The Library
and chat upload lists show a reason and the next step for each.

**Why.** Bug 30. The parser knew the reason, but both became `invalid_pdf`, so
the user only read "The PDF could not be accepted."

**Alternatives.** Store the parser's message in the job row: it needs a new
column, and parser messages hold file names and command line hints.

**How it is checked.** `tests/test_scanned_gate.py`, and on the laptop: BAD04,
BAD05, BAD13 and BAD14.

## DD-127. On a phone the source list opens above its button

**What.** Up to 760px wide, the Sources button gets its own row, and the list
opens above it at the full width of the message box, at most 40% of the screen
height.

**Why.** Bug 40. The list was pinned 5rem from the bottom of the screen, but the
button is higher than that, so the list covered it.

**Alternatives.** A bigger fixed distance: the button moves when the question box
grows. Placing the list with a script: more code for what CSS can do.

**How it is checked.** `tests/test_web_css.py`, and in Chrome on the laptop at
375x740, 640x360, 683x384 and 760x500.

## DD-128. A sideways page is turned upright before it is read

**What.** If most characters on a page run sideways or upside down, the
pdfplumber parser turns the page so they read left to right, then reads it as
usual. The citation preview keeps the page as shown and reads its words in the
same direction, so the highlight lands on it.

**Why.** Bug 34. pdfplumber put sideways lines in the wrong order, about one word
per line, so a fact on a rotated page could not be found.

**Alternatives.** Turning every page with a `/Rotate` flag: it breaks landscape
pages whose text already shows upright. Passing only pdfplumber's direction
options: each word still ends up on its own line. PyMuPDF: AGPL (DD-033).

**How it is checked.** `tests/test_rotated.py`, and LAY12 and CIT04 in the app.
PDFs with sideways pages uploaded before this must be deleted and uploaded again.

## DD-129. A citation names the page that holds the fact

**What.** A chunk that covers several pages records where each page's text starts
(`page_starts` in the chunk details). For each answer sentence with a marker,
plus any unmarked sentences before it,
code keeps the pages that hold its numbers and words. When that is not clear,
the citation keeps the whole page range. The model still sees no page number.

**Why.** Bug 29. A fact on page 1 was cited as "pages 1-2", because the citation
copied the page list of the whole chunk.

**Alternatives.** One chunk per page: it breaks paragraphs at page breaks and
changes retrieval. Always the best-matching page: it can name a wrong page.

**How it is checked.** `tests/test_generation.py::TestCitedPage`, and Q03 in the
app. PDFs uploaded before this keep the range until deleted and uploaded again.

## DD-130. Stop the agent loop on time and answer with what it has

**What.** `agents.max_loop_seconds` limits the time of the retrieval loop. When
it has passed, the loop starts no new round, answers from the evidence found so
far, and records `stop_reason` as `time_budget`. The default is `None` (off).

**Why.** Issue #53. The loop limited rounds but not time, and the slowest answer
took 140.8 s. The question timeout (DD-076) ends with an error, so evidence
already found was lost. An answer still passes the verifier when it is on, so
stopping early does not skip that check.

**Alternatives.** Refuse when time runs out: loses usable evidence. On by
default: could change results and has no measured value yet.

**Limits.** The time is checked only before a new round. A slow round or model
call is not cut; the call and question timeouts still cover those. Planning,
the final answer and verification are not counted.

**How it is checked.** `tests/test_agentic.py`: no limit and a long limit run
all rounds, a tiny limit answers after round 1, and bad values are rejected.
Fingerprints with the limit off are the same as before.

## DD-131. The web UI shows the source and the waiting state plainly

**What.** A cited source shows the page image first. The passage is folded under
it, without pipe table marks. On a wide screen the source panel sits beside the
answer. A question in progress shows the time passed and a Stop button. A failed
question stays in the chat with a Try again button. Enter sends, Shift+Enter adds
a line. On a touch screen Enter adds a line.

**Why.** A UI review at 1440px and 375px found that the page image was off screen,
the passage showed `| --- |`, the panel covered the answer, and a wait of minutes
showed only three dots.

**Alternatives.** Draw passage tables as HTML: more code, and the page image
already shows the real table. Change the stored chunk text: the model reads it,
so only the display is cleaned.

**Limits.** Stop ends the request from the browser. A model call that has already
started is not cut. The "sources disagree" warning is still lost on reload.

**How it is checked.** `tests/test_web_passage.py` for the passage cleaning,
`tests/test_api.py` and `tests/test_web_css.py` for the pages, and a manual check
at 1440px and 375px.

---

## DD-132. The notebooks warm the model with a real answer

**What.** The Ollama cell installs `zstd` before the Ollama installer. After the
pull it asks the model one long prompt and waits up to 10 minutes.

**Why.** Ollama 0.40.19 needs `zstd` to unpack, and Colab does not have it. On a
Colab T4 the first answer after a load took over 60 s, so the first question
timed out. Loading the model alone did not prevent this.

**Alternatives.** A longer model timeout: every slow call would then wait longer.
Asking a test question by hand before the demo: easy to forget.

**Limits.** The setup can take about a minute longer. Kaggle uses the same cell and
was not run.

**How it is checked.** `tests/test_notebooks.py`, and a fresh Colab run: the
first question took 15.7 s.

---

## DD-133. A lighter UI with a side menu that folds and resizes

**What.** One light blue and amber palette. Signed-in pages share a side menu that
is closed by default, opens and resizes by dragging its edge, and remembers both
in the browser. Sign out and the email are in an Account window. The library can
search, filter, sort and fold documents, shows each file's size, and marks a
version "Newest" only when its date is clearly after all others (DD-007 rules).
The source panel in chat can be opened and resized on wide screens.

**Why.** The old pages were plain and the library showed little about each file.

**Alternatives.** A front-end framework or an icon package: a new dependency and a
build step for what CSS, one script and an SVG sprite do. Searching in the
database: the page already holds every document of the user.

**Limits.** The panel shows the cited page as before. It has no page-by-page reader.

**How it is checked.** `tests/test_api.py` (newest mark, file size, escaping),
`tests/test_web_css.py`, and a manual check on a wide screen and a phone width.

## DD-134. Turn on tables, figures and scans in the Colab demo

**Decision.** The Colab demo installs the `docling` extra and sets `MAX_FIGURES=8`,
`RAG_OCR=1` and `JOB_TIMEOUT_S=900`. `RAG_OCR=1` is a new setting that turns on the
DD-067 OCR for pages with no text layer. The default stays off everywhere else, so the
Docker image and the laptop stack behave as before. `prefetch_models` now loads the
Docling models before the first upload when the parser is `docling`.

**Why.** The client now asks for tables, pictures and poor scans. This changes DD-100
for the demo only: the first brief said no scanned PDFs. All three features already
existed (DD-067, DD-096, DD-104) and only had to be switched on.

**Alternatives.** `unstructured` with `hi_res` (does the same job; not measured against
Docling here). Send page images to the vision model at answer time (too slow).

**How it is checked.** `tests/test_figures.py` and `tests/test_notebooks.py`, then a
manual Colab run with a table, a figure and a scanned-page question.

**Limits.** Tesseract reads clean scans better than tilted or blurred photos. OCR stops
at 20 pages per file. Scan accuracy is not measured.

**Changed the same day.** The first Colab run of `v1.13-demo` showed that Docling is too
heavy for a free T4 session (bug 52). The demo now keeps Docling off (`v1.14-demo`) and
keeps `RAG_OCR=1`. Tables are read as plain text and pictures are not read.
