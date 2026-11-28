# Security threat model

The web workspace treats questions, PDF bytes, extracted passages, and model
responses as untrusted. The deployment protects account credentials, session
tokens, each user's PDFs and derived indexes, chat history, and availability
of the API and worker. The offline CLI and notebook run with the operator's
own files and operating-system permissions.

## Trust boundaries

- The browser reaches FastAPI through the local API port or an HTTPS reverse
  proxy. The API checks the session and request origin. State-changing actions
  on an existing session also require its CSRF token.
- The API and worker use the `rag_app` login. Each owner-scoped transaction
  sets `rag.user_id` after authentication or job lookup. PostgreSQL enforces
  row-level security on tenant tables. The `rag_admin` login is reserved for
  migrations and maintenance.
- Redis and the model server are private services in the Compose deployment.
  Redis holds queued job identifiers, quota counters, and cached answers.
  The model endpoint receives questions and retrieved passages. Treat that
  endpoint and its operators as trusted with those excerpts.
- PDF extraction, OCR, and indexing run in an ingestion subprocess managed
  by the arq worker. Rendering a citation preview also processes the stored
  PDF in the API. The app image runs as a non-root user and Compose starts it
  with `no-new-privileges`.

## Threats and controls

| Threat | Current controls | Remaining exposure |
| --- | --- | --- |
| Prompt injection in a PDF or question | Prompts containing document text include `DOCUMENT_TEXT_IS_DATA`. Retrieval is scoped to the selected versions in the user's library. The pipeline validates evidence labels, attaches pages in code, and refuses when evidence is insufficient or required verification is unavailable. The model produces text and structured decisions for pipeline code to validate. | A hostile or misleading source can still influence what the model writes, and a verifier can accept a bad answer. Check important claims against the cited passage and the original PDF. [OWASP on prompt injection](https://genai.owasp.org/glossary/prompt-injection/) |
| Malicious or costly PDFs | The upload checks the content type, PDF signature, and byte cap. Parsing checks page and OCR limits. Defaults are 32 MiB per upload, 200 pages, and 20 OCR pages. The Linux ingestion subprocess has a time and memory budget. The worker terminates it on timeout and records a job error. | PDF and OCR libraries handle complex input. A parser defect may affect ingestion or citation rendering. Keep dependencies patched and run the stack on a dedicated host or network for untrusted uploads. |
| Account abuse and stolen sessions | Argon2 hashes passwords. Opaque session tokens are hashed in PostgreSQL and expire after 12 hours by default. Logout revokes the session. The session cookie is `Secure`, `HttpOnly`, and `SameSite=Lax`. The API checks CSRF tokens and explicit origins. Redis applies IP limits to registration and both IP and account limits to login and questions. Question limits include a per-account daily quota. | Public registration and requests spread across accounts or networks can still consume capacity. Configure trusted proxy addresses for correct client-IP limits. Use edge rate limiting or restrict registration traffic at the proxy for a private workspace. |
| Cross-account access to files, search, citations, or chats | The API scopes reads and mutations to the authenticated owner. PostgreSQL applies row-level policies and `rag_app` lacks `BYPASSRLS`. Verified-answer cache keys include the owner, selected versions, and library revision. | The API and worker are trusted to choose the owner context. A compromised runtime, database administrator, or Docker host can put multiple accounts at risk. Keep database credentials, network access, and host privileges restricted. |
| Stored browser content and metadata leaks | The workspace escapes stored text in templates, inserts model tokens as text, and serves a restrictive content security policy on workspace pages. The API sets `Cache-Control: no-store`. Logs carry request IDs, and PostgreSQL records login, logout, and document deletion events. | Protect logs, metrics, database dumps, Redis data, and deployment settings. The raw PDF endpoint serves the original document to its owner. Browser PDF handling and shared operator access remain part of the deployment's risk surface. |

## Operate the deployment safely

- Keep PostgreSQL, Redis, and model servers private. Terminate TLS for remote
  users, keep the API loopback binding when the proxy runs on the same host,
  and restrict the metrics and API documentation routes at the proxy.
- Store `.env` and archive copies in restricted locations. Keep database
  passwords distinct and rotate them using the runbook. A database archive
  contains the document and account state at backup time.
- Review `X-Request-ID` and service logs together during an incident. For a
  suspected credential or session compromise, pause external traffic, keep
  the audit evidence private, and evaluate which sessions need revoking
  before reopening. Restoring an older archive can reinstate older sessions.
  [Deployment runbook](DEPLOY.md)

## Verification

The API tests cover session and CSRF checks, account rate limits, rejected
uploads, and cross-owner denials for search, documents, citations, and chat.
Storage integration tests exercise row-level isolation independently of
the request handlers. The pipeline tests cover refusal and citation
validation. The CPU Compose smoke exercises registration, an accepted and
a rejected upload, a streamed answer, and the highlighted citation page.
[Architecture](ARCHITECTURE.md)
