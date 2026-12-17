# Final test set (DD-099, DD-105)

The old `benchmark/` is not changed. This set is for the final product run (F8).
It is a new set, and no document here was used in tuning.

## Files
- `documents/`: 10 PDFs. 8 are CC-BY 4.0 arXiv papers and 2 are NIST reports (US government, public domain).
- `documents_metadata.json`: source URL, licence, page count, sha256 and retrieval date for each PDF.
- `questions.json`: 120 questions (49 dev, 71 eval), written by Claude, to be audited by a person (DD-110).
- `questions.template.json`: one example row. Copy the shape; do not copy the placeholders.

## Rules (written before any run)
1. Questions and gold answers were first meant to be written by a person. On 2026-12-17 Manish asked Claude to write them from the PDF text (DD-110). A person audits them (rule 6). No LLM judge scores them.
2. About 120 questions. At least 30 `table`, 20 `figure`, 25 `unanswerable` (including false-premise questions). The rest are text and multi-part. At least 8 of the 10 PDFs must have questions.
3. Every answerable question has a short gold `answer`, one or more `evidence_pages` (1-based), and optional `alternative_answers`. An unanswerable question has `answer: null` and `evidence_pages: []`.
4. Split: about 40% `dev`, 60% `eval`, in every type and document. `dev` is for tuning. `eval` is not looked at until the final run (F8).
5. Scoring is deterministic (`src/evaluation/metrics.py`): number and term match, page match, and abstention for unanswerable questions. No LLM judge: do not pass `--judge`.
6. After the final run, a person checks 20% of the eval answers (a random sample with a fixed seed) and records the result next to the run.

## Commands
- Look at a page: `python -m src.cli inspect-page --pdf benchmark-final/documents/<file>.pdf --page <n>`
- Check the set: `python -m src.cli validate-benchmark --final --questions benchmark-final/questions.json --documents-dir benchmark-final/documents --manifest benchmark-final/documents_metadata.json`
  (it fails until the minimum counts are met)
- Run it (later): `python -m src.cli run-benchmark --questions benchmark-final/questions.json --pdf-dir benchmark-final/documents`
- Run it with the final model on Kaggle: `notebooks/kaggle_benchmark.ipynb`. It serves the model with Ollama and adds `--llm-url <url> --llm-model <name> --figures 8` (DD-106).

## Licence note
CC-BY covers the paper. A few figures inside a paper may come from a third party. The PDFs are used only to test retrieval, with the source and licence recorded in the manifest.
