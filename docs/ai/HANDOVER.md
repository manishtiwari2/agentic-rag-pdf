# Handover (keep to 15 lines; overwrite each session)

- Updated 2026-12-17. Goal: final product for sir, due 27 Dec 2026. Plan: `docs/prompts/final-product.md`.
- Merged: F1 to F7 (PRs #86 to #95). PR #97: `notebooks/colab_demo.ipynb` (DD-111), the app on a Colab T4 with a `cloudflared` link. Tag `v1.0-final` is pushed on `b3f069d`; the Kaggle notebook clones it. Moving it needs Manish's yes.
- Plan for sir (testing from 19 Dec, eval 27 Dec): `C:\Users\manis\.claude\plans\partitioned-kindling-quilt.md`. Sir uses the Colab demo link in agreed test slots (laptop CPU was too slow). Guide: `docs/SIR_TEST_GUIDE.md`. Numbers template: `docs/RESULTS_FOR_SIR.md`.
- F6 done (DD-110): `benchmark-final/questions.json` has 120 questions, written by Claude from the PDF text at Manish's request. 49 dev, 71 eval. 35 table, 25 figure, 25 unanswerable. `validate-benchmark --final` passes.
- Not audited by a person yet. README rule 6: check at least 20%, plus odd table and figure ones. CSF Fig. 6 (p18) gold was only checked by the writing agent.
- F8 is half done: `docs/FUNDER_DECK.md` is a draft. Slide 7 (numbers) is empty on purpose. Do not fill it with offline numbers.
- 2026-12-21: Live Colab verification of `dc654a0` on `fix/chat-answer-quality`: `/ready` all true; exact one-page résumé uploaded in 11.11 s. Coursework 2.08 s, GPA 2.11 s, achievements 5.78 s, projects 8.15 s, formatting 1.23 s, all cited page 1. Unanswerable question refused in 2.85 s. Achievements misattributed a scholarship percentage (bug 26); prompt-only fixes failed local replay and were discarded. Operational checks passed; factual precision remains open.
- F8 blocked on Manish: 1. real-model run first (real model never ran end to end). 2. run `notebooks/kaggle_benchmark.ipynb` on a Kaggle T4 (eval split). 3. laptop run: p50 latency and peak RAM (`docker-compose.laptop.yml`, `python -m src.api.seed_demo`).
- Then: copy results to `results/final-2026/`, fill slide 7 from them, write the Ask slide.
- Not measured: real-model answer quality at cap 3, real model vs the 6 visible-instruction PDFs (DD-107), figure chunks on the laptop (no Docling in the image).
- Gotcha: `messages.insert()` with a list takes its columns from the first dict. Every row dict must list `request_id`.
- Untracked, never stage: `HANDOFF.md`, `source/`, `docs/FINAL_CHECKS_SELF.md`, `docs/PROJECT_SUMMARY.md`. Ask before any push, PR or merge.
- Verified 2026-12-20 with Docker: `python -m pytest -o addopts= -q 2>&1 | tail -8` gave 1059 passed, 2 skipped, 3 warnings (15:28). Interactive, chat, call-cap, generation and laptop tests 120 passed. Ruff and `python -m src.cli validate-benchmark` passed. Local GPA 42.29 to 10.35 s, format 36.03 to under 0.01 s (single runs with different prompt cache histories).
