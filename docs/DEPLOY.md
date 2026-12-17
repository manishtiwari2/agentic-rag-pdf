# Deployment runbook

Run the commands from the repository root. Use Docker Engine or Docker Desktop
in Linux container mode and a Compose version that supports `!override` and
`--wait`. The backup script uses Python 3.10+ on the host. Keep the same Compose
project name, files, and profiles during maintenance. The examples use the
default project and Ollama configuration. For CPU or vLLM, carry the same `-f`
and `--profile` flags into the later `docker compose` commands.
[Compose file overrides](https://docs.docker.com/reference/compose-file/merge/)

## Set up the stack

1. Run `docker info --format '{{.OSType}}'` and check that it prints `linux`.
   For a new deployment copy `.env.example` to `.env`. Keep the file private
   and fill in two distinct random passwords for `POSTGRES_PASSWORD` and
   `RAG_DB_PASSWORD`. Set `RAG_CODE_VERSION` to the version of the indexing
   code and use the same value in the API and worker.
2. Choose a configuration. The first build pulls images and Python packages.
   The GPU configurations also download model weights. Give Docker disk space
   for the build and caches. Ollama and vLLM require an NVIDIA GPU available to
   Docker. Set `HF_TOKEN` in the deployment environment if access to a gated
   Hugging Face model requires it.

   | Configuration | Start command |
   | --- | --- |
   | CPU with offline stand-ins | `docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build --wait --wait-timeout 900` |
   | 16 GB laptop CPU with the real model (DD-106) | `docker compose -f docker-compose.yml -f docker-compose.laptop.yml up -d --build --wait --wait-timeout 1800` |
   | NVIDIA GPU with Ollama | `docker compose up -d --build --wait --wait-timeout 900` |
   | NVIDIA GPU with vLLM | `docker compose -f docker-compose.yml -f docker-compose.vllm.yml --profile vllm up -d --build --wait --wait-timeout 900` |

   `LLM_MODEL` names the Ollama model or the alias served by vLLM. To change
   the vLLM checkpoint, set `VLLM_MODEL` and its full `VLLM_MODEL_REVISION`
   together. Model files live in named volumes. The migration and model
   prefetch jobs must exit successfully before the API serves requests.
   [Compose startup options](https://docs.docker.com/reference/cli/docker/compose/up/)

3. Verify readiness and check the running services.

   ```sh
   docker compose ps -a
   curl -fsS http://localhost:8000/ready
   ```

   Use `curl.exe` in PowerShell. `/ready` should return HTTP 200 with
   `status` set to `ready` and all checks true. `/health` reports API liveness.
   Create a test account at <http://localhost:8000>, upload a PDF, wait for
   **Ready**, ask a question on its version, and open a citation. Check the
   worker health as well as the API. Use the configured `API_PORT` if it differs.

### Serve over HTTPS

The default host binding is `127.0.0.1`. For access from another machine, put
a TLS reverse proxy in front of the API and keep PostgreSQL, Redis, and the
model server private. Use one HTTPS origin for the web workspace. Preserve the
public `Host`, accept forwarded scheme and client IP only from the trusted proxy,
and disable response buffering for `/ask` so Server-Sent Events reach users.
Configure the proxy request size and timeouts for uploads and long answers.
Restrict `/metrics`, `/openapi.json`, `/docs`, and `/redoc` to operators at the
proxy when publishing the app. Set `CORS_ORIGINS` only for explicit additional
origins that need API access. Use `curl.exe` in PowerShell and the public HTTPS
URL when running checks through the proxy.
[FastAPI HTTPS deployment](https://fastapi.tiangolo.com/deployment/https/) · [Security threat model](SECURITY.md)

## Upgrade an existing deployment

1. Record the current commit, image, database name, index code version, and
   model settings. Give the new app build a distinct `RAG_IMAGE` tag so the
   previous image remains available. Read the release and migration notes.
2. Schedule a maintenance window, stop the API and worker, and back up the
   active PostgreSQL database. Keep PostgreSQL running during the backup.

   ```sh
   docker compose stop api worker
   python scripts/postgres_backup.py backup /secure/backups/rag-pre-upgrade.dump
   ```

3. Check out the selected release. Update `.env` for the release and start the
   stack. Keep the same project so Compose reconnects to the existing volumes.

   ```sh
   docker compose up -d --build --wait --wait-timeout 900
   docker compose logs --tail 80 migrate prefetch-models
   curl -fsS http://localhost:8000/ready
   ```

4. Sign in and check a known document, citation, and chat. Re-upload affected
   PDFs as new versions when `RAG_CODE_VERSION` or index-affecting settings
   change. Stored vectors are keyed by owner, file hash, index configuration,
   and code version. Plan a separate migration for a PostgreSQL major-version
   upgrade.

To roll back after a schema change, use the previous app release and settings
with a new database restored from the pre-upgrade archive. Rehearse the restore
before production cutover. Writes made after the snapshot need their own
recovery plan.

## Back up PostgreSQL

Create a private backup directory on a filesystem that supports hard links.
The script publishes a new archive after `pg_dump` succeeds. Choose a fresh
filename for each backup and keep encrypted copies off the database host.
PostgreSQL stores accounts, sessions, PDF bytes, chunks, vectors, job records,
and chat history. Treat the archive as confidential. Maintain a separate
protected copy of the deployment settings and secrets. Redis stores the work
queue, rate counters, and short-lived cached answers. PostgreSQL retains the
upload records the worker uses to recover pending jobs.

```sh
python scripts/postgres_backup.py backup /secure/backups/rag-2026-11-28.dump
```

The script accepts `--env-file` and `--project-name` before `backup` or
`restore` when the running stack uses those options. Substitute an existing
backup directory and give operators access to it through local permissions.
[PostgreSQL custom archives](https://www.postgresql.org/docs/16/app-pgdump.html)

## Restore and switch to the recovered database

1. Use an archive from a trusted deployment. Keep PostgreSQL running. Restore
   into an unused database name. The script verifies the archive can be listed,
   creates an empty database, and restores in one transaction. A failure after
   database creation can leave an empty target. Use a fresh name for a retry.

   ```sh
   python scripts/postgres_backup.py restore /secure/backups/rag-2026-11-28.dump --database rag_restored
   ```

2. Stop writes before switching. Record the original `RAG_DB_NAME`, then set
   `RAG_DB_NAME=rag_restored` in `.env`. Bring up the stack with the app and
   index settings appropriate for the snapshot. The migration job applies
   schema revisions and grants the runtime role its permissions.

   ```sh
   docker compose stop api worker
   # Edit .env and save the new database name before starting the stack.
   docker compose up -d --wait --wait-timeout 900
   curl -fsS http://localhost:8000/ready
   ```

3. Check a known PDF and its saved chat before reopening traffic. Keep the
   original database available for rollback. Restored sessions return to the
   snapshot state. Apply your incident response plan if a restore would
   reinstate sessions or documents that were later revoked or removed.
   [PostgreSQL archive restore](https://www.postgresql.org/docs/16/app-pgrestore.html)

## Rotate secrets

1. Stop the API and worker to avoid writes during rotation.

   ```sh
   docker compose stop api worker
   docker compose exec postgres psql -U rag_admin -d postgres
   ```

2. In `psql`, run `\password rag_admin`, enter the new password at both
   prompts, and exit with `\q`. Set `POSTGRES_PASSWORD` in `.env` to match.
   PostgreSQL uses this variable to initialize a fresh volume. Rotation of
   an existing role requires the database password change as well.
3. Set `RAG_DB_PASSWORD` to a different new credential. Bring the stack up so
   `migrate` changes `rag_app` and the API and worker pick up the new values.

   ```sh
   docker compose up -d --wait --wait-timeout 900
   docker compose logs --tail 80 migrate
   curl -fsS http://localhost:8000/ready
   ```

4. Verify login and a test upload. Rotate Hugging Face or external model API
   credentials at the provider and recreate the services that consume them.
   The Compose stack passes `HF_TOKEN` to the model prefetch service and vLLM.
   A custom remote endpoint can pass `LLM_API_KEY` to the API through its
   runtime environment. Web sessions are opaque tokens stored as hashes in
   PostgreSQL. Database password rotation preserves those sessions.

## Troubleshoot

| Symptom | Check |
| --- | --- |
| Compose cannot start | Run `docker info` and `docker compose config --quiet`. Check the three required settings and the host port. Keep the full interpolated Compose config private because it contains credentials. |
| `/ready` returns 503 | Read the `database`, `redis`, and `llm` results. Run `docker compose ps -a` and `docker compose logs --tail 100 api migrate postgres redis`. Check the captured request ID against API logs. |
| Models fail to load | Look at `docker compose logs --tail 100 prefetch-models ollama-model` for the Ollama configuration or `docker compose logs --tail 100 prefetch-models vllm` for vLLM. Check downloads, disk, model tag, and GPU access. |
| Upload stays queued or fails | Check the library job status and `docker compose logs --tail 100 worker`. Confirm Redis and the worker are healthy. A PDF can exceed the size, page, OCR, time, or memory limits. |
| Sign-in succeeds but the page returns to login | Open `http://localhost` for loopback or the public HTTPS URL. Check Secure cookies, the proxy's forwarded scheme, and the request origin. |
| Search asks for re-indexing | Upload a new version using the active index code version and retrieval configuration. |

Use `docker compose down` with the same profile flags to stop the stack and
retain named volumes. `down --volumes` deletes project volumes, including
the database and model caches.

## Run a small load test

Start a disposable CPU Compose project and confirm `/ready` first. From the
repository root, run the locked Locust scenario on Python 3.13.

```sh
uv run --locked --python 3.13 --group loadtest --extra dev locust -f scripts/locustfile.py --headless --host http://localhost:8000 --users 2 --spawn-rate 1 --run-time 25s --stop-timeout 10 --exit-code-on-error 1
```

Use the disposable project's loopback port. Each virtual user registers,
signs in, and uploads a generated two-page PDF. Once indexing finishes, it
loads the library and asks a question every six to eight seconds. Check for
zero failures and a `POST /ask` row. An error event in an HTTP 200 stream
counts as a failure, and a run with zero `/ask` requests exits nonzero.

The scenario creates test accounts and documents in the chosen project.
Remove the disposable project and its volumes when finished. Repeated
questions may use the answer cache. Interpret these timings as a workflow
smoke on the CPU stack.
[Locust headless mode](https://docs.locust.io/en/stable/running-without-web-ui.html)
