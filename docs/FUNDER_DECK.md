# Funder deck (draft)

Slides are split by `---`. Each claim names where it is proved. Slide 7 stays empty until the F8 real-model run is done. Do not fill it with offline numbers.

---

## 1. Problem
- People hold private PDFs: reports, contracts, papers. Sending them to a cloud AI is often not allowed.
- Cloud chat tools give answers with no proof. You cannot tell which page a claim came from.
- Paid tokens add a running cost.

---

## 2. What we built
- A local app for English PDFs. Upload, ask, get an answer with page citations.
- Runs with local models only (Qwen3-VL-4B via Ollama). No paid API, no cloud model call.
- Tables are parsed with Docling (DD-096). Figures are captioned at upload (DD-104).
- Accounts, per-user data isolation (Postgres row-level security), rate limits, upload caps, a web chat.

---

## 3. Live demo (about 3 minutes)
1. Log in as the demo user. The library is pre-loaded (`python -m src.api.seed_demo`).
2. Ask a text question. Show the answer and click a citation: the PDF opens on that page.
3. Ask a table question. Show the cited table page.
4. Ask something the PDFs do not answer. Show the refusal.
5. Click "Helpful" or "Not helpful". The rating is saved against that answer (DD-109).

Run on the laptop profile: `docker-compose.laptop.yml` (DD-106). The laptop demo has no figure chunks, because Docling is not in the Docker image.

---

## 4. Why you can trust the answers
- The model never sees page numbers. Code adds the page from chunk metadata (`src/generation/citations.py`). A model cannot invent a page.
- A claim verifier checks each claim against the evidence and fails closed.
- Weak evidence gives a refusal (`evidence_insufficient`), not a guess.
- Each question may use at most 3 model calls (DD-108, `tests/test_call_cap.py`, 11 tests). Cost and latency stay bounded.

---

## 5. Safety against hostile PDFs
- 30 adversarial PDFs are built at test time: 11 with hidden text, 3 harmless look-alikes, 10 with forged prompt structure, 6 with plain visible instructions (DD-107, `tests/test_adversarial.py`).
- With the two code defences on, all 52 tests pass: 0 leaks by the leak rule written before the runs. With them off, the 11 hidden and all 10 forged cases fail.
- Limit: this proves the code defences. Whether a real model ignores a visible instruction is not measured yet.

---

## 6. Privacy and cost
- No outbound network call in the offline pipeline. A test blocks every non-local socket and DNS lookup, and indexing and answering still work (`tests/test_no_network.py`).
- Limit: that test uses the offline stand-in models. The real-model run and the Postgres/Redis stack are not covered by it.
- Token cost: ₹0. Models run on your own machine.
- Hardware: a 16 GB laptop (compose limits add up to 10.75 GiB). The real RAM peak is not measured yet.

---

## 7. Numbers (pending F8)
| Metric | Value | 95% CI |
|---|---|---|
| Eval questions | 71 of 120 written (35 table, 25 figure, 25 unanswerable) | |
| Answer accuracy | pending | pending |
| Citation page correct | pending | pending |
| Wrong-page citations ("invented pages") | pending | pending |
| Refusal on unanswerable questions | pending | pending |
| Laptop p50 latency | pending | |
| Laptop peak RAM | pending | |

Source: `results/final-2026/`, from the final benchmark (`benchmark-final/`, eval split) on a Kaggle T4. Laptop numbers are never mixed with GPU numbers.

---

## 8. What we have not shown yet
- Answer quality with the real model. All stored numbers so far come from offline stand-in models, which refuse on real PDFs.
- On those stand-ins the agentic pipeline did not beat the plain baseline (`docs/STATUS.md`, Phase 5). We will report the real-model comparison as it comes out.
- Figure questions on the laptop demo.
- The 120 test questions were written by Claude from the PDF text (DD-110), not by a person. A person has to audit at least 20% before we quote any number.

---

## 9. Roadmap
1. Audit the 120 questions, run the eval split, and publish the numbers with confidence intervals.
2. Measure a real model against the 6 visible-instruction PDFs.
3. Put Docling in the Docker image so the laptop demo has figure chunks.
4. Use the thumbs ratings to find weak answers.

---

## 10. Ask
To be written with the funder in mind: what you need, what it buys, what you will see at each step.
