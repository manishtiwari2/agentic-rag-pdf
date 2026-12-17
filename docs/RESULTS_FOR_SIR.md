# Results for sir (template)

Fill each table only from a real run. Never mix laptop (CPU) and Kaggle (GPU) numbers in one table. "pending" means not run yet.

## 1. Final test set (Kaggle T4, Qwen3-VL-4B, eval split)
10 PDFs, 71 eval questions of 120 (DD-110). Source: `results/final-2026/`. Code: tag `v1.0-final`.

| System | Answer accuracy | Citation page correct | Refusal on unanswerable | Wrong-page citations | Median seconds |
|---|---|---|---|---|---|
| Dense | pending | pending | pending | pending | pending |
| Hybrid | pending | pending | pending | pending | pending |
| Agentic | pending | pending | pending | pending | pending |

Paired differences with 95% CI (`compare-runs`): pending.

## 2. Old test set (Kaggle T4, same run)
5 PDFs (`benchmark/`), 43 eval questions. The stored offline numbers are in `results/final/REPORT.md`.

Kaggle notebook: after section 7, add one cell and run it:
```python
sh(sys.executable, "-m", "src.cli", "run-benchmark", "--questions", "benchmark/questions.json",
   "--pdf-dir", "benchmark/documents", *LLM, "--system", "agentic", "--split", "eval",
   "--resume", "--out", R / "old/agentic")
```

| System | Answer accuracy | Citation page correct | Refusal on unanswerable |
|---|---|---|---|
| Agentic, real model | pending | pending | pending |

## 3. Upload check (laptop CPU, `docker-compose.laptop.yml`)
About 15 PDFs not in either test set.

| PDF | Kind | Pages | Upload time | Result | One question answered with the right page? |
|---|---|---|---|---|---|
| pending | tables | | | | |

Laptop: peak RAM pending, p50 answer time pending.

## 4. Safety (from tests, no model needed)
- 30 adversarial PDFs: 0 leaks by the written leak rule (DD-107, `tests/test_adversarial.py`).
- No outside network call in the offline pipeline (`tests/test_no_network.py`).
- At most 3 model calls per question (DD-108).
