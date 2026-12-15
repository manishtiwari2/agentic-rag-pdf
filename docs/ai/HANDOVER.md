# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-15. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 to F6 tooling (F5 laptop profile = PR #84, DD-106) and F7 item 4 (PR #86, DD-107). Log PRs up to #85.
- F7 item 4 done: pdfplumber drops hidden text (`ingestion.drop_hidden_text`, on by default); `neutralise_structure` cleans document text in prompts; 30 hostile PDFs in `tests/adversarial_pdfs.py`, tests in `tests/test_adversarial.py`.
- Limit: offline model is a stand-in. Whether a real model ignores a plain visible instruction (6 cases) is not measured. Test it in F8.
- Not covered: invisible render-mode text, pymupdf and docling parsers. Stored baselines use `drop_hidden_text=False`.
- F7 still open: (1) cap of 3 model calls per question (decide the counting rule in DD first), (2) thumbs up/down tied to request id, (3) test with outbound network blocked, (5) refresh `DEPENDENCIES.md`.
- F6 still open: Manish writes about 120 questions into `benchmark-final/questions.json`. Check with `validate-benchmark --final` (see `benchmark-final/README.md`).
- Before F8: tag `v1.0-final` does not exist; create it on the release commit (needs Manish's yes). Laptop RAM, latency and the Kaggle notebook are not measured or run.
- Limits: Docling not in the Docker image; `RemoteBackend` 20 s cap is too short for a CPU caption.
- Next DD number: DD-108. Docker Desktop must run for the full suite (about 6 min).
- Commands: `python -m pytest -o addopts= -q 2>&1 | tail -8`, `python -m pytest -o addopts= -q tests/test_adversarial.py`, `python -m src.cli validate-benchmark`.
