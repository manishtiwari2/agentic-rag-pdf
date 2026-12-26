# Environment: everything the app needs

## Standalone CLI

Model and retrieval settings live in `src/config.py` and can be overridden
with CLI flags. Local models do not require an API key.

| Need | Required? | What it is |
|---|---|---|
| Python 3.10 to 3.13 | yes | CI tests 3.10 and 3.13 |
| NVIDIA GPU, 16 GB (T4 or better) | for real models | The real stack used 6.15 GB in the T4 smoke run. Without a GPU, use `--offline` stand-in models. |
| Tesseract binary | only for scanned PDFs | System install. `pytesseract` only calls it. |
| Hugging Face cache (`HF_HOME`) | optional | Where models download to. Default `~/.cache/huggingface`. |
| `HF_TOKEN` | no | Only needed if a model becomes gated. Never commit it. |

## Web service

Set `RAG_RERANKER_MIN_SCORE` to a finite raw score to enable or override the
reranker floor for the API. Use a score calibrated for the active reranker.
The model-backed preset leaves the floor off when this variable is unset.

Set `RAG_RETRIEVAL_STRATEGY=adaptive` to try a verified hybrid answer before
running the full agent loop. The API defaults to `agentic`.

Set `WORKER_EMBEDDING_BATCH_SIZE` to the number of PDF chunks embedded and
written at a time. It defaults to 8. Changing it preserves the stored
index key.

## Docker Compose

Copy `.env.example` to `.env` or set the variables in your shell. Fill
`POSTGRES_PASSWORD`, `RAG_DB_PASSWORD`, and `RAG_CODE_VERSION` before
starting Compose. The first password belongs to the
database administrator and the second to the API and worker. Set
`RAG_CODE_VERSION` consistently across a deployment. The API is published
on `127.0.0.1:8000` by default. Set `API_PORT` to change the host port.

Start the default stack with an NVIDIA GPU available to Docker.

```console
docker compose up --build --wait
```

Use the CPU override for development and CI with offline models.

```console
docker compose -f docker-compose.yml -f docker-compose.cpu.yml up --build --wait
```

Use the vLLM profile to serve a Hugging Face model through vLLM. Set
`VLLM_MODEL` and its full `VLLM_MODEL_REVISION` together to change the
checkpoint. `LLM_MODEL` is the shared API model
name and selects the Ollama model in the default stack.

```console
docker compose -f docker-compose.yml -f docker-compose.vllm.yml --profile vllm up --build --wait
```

Use the same files and profile with `docker compose down` to stop the
current stack before switching model servers. The named volumes retain
documents and model files across `down` and `up`.
[Compose file overrides](https://docs.docker.com/reference/compose-file/merge/)

## PostgreSQL backup and restore

Run these commands from the repository root while the PostgreSQL service
is running.

```console
python scripts/postgres_backup.py backup rag.dump
python scripts/postgres_backup.py restore rag.dump --database rag_restored
```

The backup contains database records, uploaded PDFs, and vectors. Store it
with the same access restrictions as the database. The script creates a
new archive path for each backup. Restore requires an unused database name
and loads the archive in one transaction. Database roles come from the
Compose migration job. A failed restore after database creation can leave
an empty target.

To serve restored data, stop the stack with the same Compose files and
profile, set `RAG_DB_NAME=rag_restored`, and start it again. The migration
job grants the app role access before the API and worker start. Use
`--project-name` or `--env-file` before the backup subcommand when the
running stack uses those flags.
[PostgreSQL archive restore](https://www.postgresql.org/docs/16/app-pgrestore.html)

## Web runtime environment

The Compose files supply these values from service defaults and `.env`.
For a standalone API or worker, set `DATABASE_URL`, `REDIS_URL`, and
`RAG_CODE_VERSION` in its process environment. A Compose override can pass
additional settings to the runtime containers. Keep secrets in a protected
deployment environment.

| Variable | Secret? | Plain-English meaning | Example |
|---|---|---|---|
| `DATABASE_URL` | if it contains a password | Where PostgreSQL is and which role to use | `postgresql+psycopg://rag_app@postgres:5432/rag` |
| `PGPASSWORD` | yes | PostgreSQL password when supplied separately, as in Compose | `RAG_DB_PASSWORD` in Compose runtime services |
| `REDIS_URL` | if it contains a password | Redis endpoint | `redis://redis:6379/0` |
| `RAG_CODE_VERSION` | no | Version of the indexing code, shared by the API and worker | version of the deployed index format |
| `LLM_BASE_URL` | no | The OpenAI-compatible model server | `http://ollama:11434/v1` |
| `LLM_MODEL` | no | Which model name to ask for | `qwen3:4b-instruct-2507-q4_K_M` |
| `LLM_API_KEY` | yes | Optional credential for a custom model server | provider-issued credential |
| `SESSION_SECONDS` | no | How long the opaque database session lasts | `43200` |
| `STORAGE_BYTES` | no | Per-user storage cap in bytes | `268435456` |
| `DAILY_QUESTIONS` | no | Per-user daily quota | `100` |
| `JOB_TIMEOUT_S` | no | Ingestion time limit | `240` |
| `RAG_OCR` | no | `1` reads scanned pages with Tesseract (DD-134) | `0` |
| `JOB_MEMORY_BYTES` | no | Ingestion process memory limit on Linux | `8589934592` |
| `CORS_ORIGINS` | no | Which websites may call the API | `https://rag.example.org` |
| `HF_HOME` | no | Model cache folder (a Docker volume) | `/data/hf` |

The PDF parser limits and question deadlines are defined in `src/config.py`.
Review the runbook for backup, recovery, and password rotation.
[Deployment runbook](../DEPLOY.md)

`RAG_MODEL_DTYPE` (`auto`, `float16`, `bfloat16` or `float32`) sets the weight precision of the embedder and the reranker. The laptop profile uses `bfloat16` to halve their RAM (DD-106).
