# Approved dependencies

Only these packages may be installed or imported. Anything else needs Manish's
OK and a new row here, with its licence. No AGPL code at runtime.
Source of truth: `pyproject.toml` (extras and groups) and `uv.lock`. Refreshed 2026-12-17.

## Core (always installed)
| Package | Where | Licence | Why |
|---|---|---|---|
| pdfplumber | `pyproject.toml`, `requirements.txt` | MIT | Default PDF parser |
| numpy | same | BSD-3 | Vectors, exact index fallback |

## Optional extras (`pip install .[name]`)
| Extra | Packages | Licence | Why |
|---|---|---|---|
| `faiss` | faiss-cpu | MIT | Fast vector index. The numpy index is the exact fallback |
| `retrieval-models` | torch, transformers, sentencepiece | BSD-3, Apache-2.0, Apache-2.0 | bge-m3 and the reranker |
| `cpu` | retrieval-models + CPU torch | as above | Offline stand-in profile |
| `models` | retrieval-models, accelerate, bitsandbytes | Apache-2.0, MIT | Qwen3 on a T4 (`device_map="auto"`, 4-bit NF4) |
| `docling` | docling | MIT | Table parser (TableFormer), OCR off. DD-096. Approved 2026-12-09 |
| `colab` | pytesseract | Apache-2.0 | OCR for scanned pages (DD-067). Needs the Tesseract binary |
| `postgres` | sqlalchemy, alembic, psycopg[binary], pgvector | MIT, MIT, LGPL-3.0, MIT | Database, migrations, vector type. psycopg is dynamically linked |
| `api` | fastapi (brings starlette), uvicorn, argon2-cffi, redis, arq, openai, prometheus-client, httpx, pytesseract, jinja2 | MIT, BSD-3, MIT, MIT, MIT, Apache-2.0, Apache-2.0, BSD-3, Apache-2.0, BSD-3 | API server, password hashing, job queue, one client for Ollama and vLLM, `/metrics`, HTML templates |
| `pymupdf` | pymupdf (<2) | AGPL-3.0 | Optional parser backend, off by default (`parser: pdfplumber`). Never in the default runtime |

## Dev and test
| Package | Where | Licence | Why |
|---|---|---|---|
| pytest | extra `dev` | MIT | Tests |
| nbformat, nbclient, ipykernel | extra `dev` | BSD-3 | Run the notebooks in tests |
| pymupdf (<2) | extra `dev` | AGPL-3.0 | **Test fixtures only.** Never import it in runtime code |
| ruff, mypy, pip-audit, bandit, pytest-cov | group `quality` | MIT, MIT, Apache-2.0, Apache-2.0, MIT | CI quality gates |
| testcontainers | group `integration` | Apache-2.0 | Postgres and Redis in tests |
| locust | group `loadtest` | MIT | Small load test |

## Vendored and tooling
| Item | Where | Licence | Why |
|---|---|---|---|
| htmx 2.0.11 | `src/web/static/htmx-2.0.11.min.js` | 0BSD | UI interactions without a Node build |
| uv | `Dockerfile` (pinned by digest) | MIT / Apache-2.0 | Lockfile and installs |
| cloudflared | `notebooks/colab_demo.ipynb` only (downloaded in Colab) | Apache-2.0 | Free https link to the Colab demo. Not used by the app. DD-111. Approved 2026-12-17 |
| zstd (system package) | Colab and Kaggle notebooks only (apt) | BSD-3-Clause | The Ollama installer unpacks with it. Not used by the app. DD-132. Approved 2026-12-24 |

## Services (Docker images, pinned by tag and digest)
| Image | Used in |
|---|---|
| `pgvector/pgvector:0.8.2-pg16-bookworm` | `docker-compose.yml` |
| `redis:7.4.12-alpine` | `docker-compose.yml` |
| `ollama/ollama:0.40.19` | `docker-compose.yml` (laptop profile) |
| `vllm/vllm-openai:v0.21.0` | `docker-compose.vllm.yml` (optional) |
| `python:3.13.18-slim-bookworm` | `Dockerfile` |

## Never add
- LangChain or LlamaIndex. The pipeline is our own and is tested.
- Any package with `trust_remote_code` models.
- Packages an AI suggests that you cannot find on PyPI. They may be hallucinated.
