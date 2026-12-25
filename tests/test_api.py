"""Integration tests against disposable PostgreSQL and Redis instances."""

# ruff: noqa: E402

import asyncio
import base64
import json
import re
import socket
from dataclasses import replace
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

# Keep the base test install usable without the api and postgres extras.
pytest.importorskip("arq")
pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")

import httpx
from arq.worker import Worker
from arq.connections import RedisSettings
from fastapi.testclient import TestClient
from openai import OpenAI
from redis.exceptions import RedisError
from sqlalchemy import func, select

from src.api.app import create_app
from src.api.auth import SESSION_COOKIE
from src.api.jobs import QUEUE, RETRY_WINDOW, deserialize_job, serialize_job
from src.api.llm import RemoteBackend
from src.api.settings import Settings
from src.api import seed_demo
from src.api import worker as ingestion_worker
from src.api.worker import ingest, shutdown, startup
from src.config import GenerationConfig
from src.errors import GenerationError
from src.generation.prompts import ABSTENTION_SENTENCE
from src.storage.database import tenant_transaction
from src.storage.schema import jobs, users

from . import pdf_fixtures

PASSWORD = "a strong test password"
PDF = pdf_fixtures.structured_pdf()
QUESTION = "What recall did the hybrid system achieve?"


@pytest.fixture
def settings(engine, redis_url, monkeypatch):
    db_url = engine.url.render_as_string(hide_password=False)
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("REDIS_URL", redis_url)
    monkeypatch.setenv("RAG_CODE_VERSION", "api-tests")
    monkeypatch.setenv("RAG_OFFLINE", "1")
    return Settings(db_url, redis_url, "api-tests", offline=True, daily_questions=1)


def client(settings, engine=None):
    return TestClient(
        create_app(settings, engine=engine),
        base_url="https://testserver",
        client=(f"2001:db8::{uuid4().hex[:4]}", 50000),
    )


def sign_in(browser):
    email = f"{uuid4().hex}@example.test"
    credentials = {"email": email, "password": PASSWORD}
    assert browser.post("/auth/register", json=credentials).status_code == 201
    result = browser.post("/auth/login", json=credentials)
    assert result.status_code == 200, result.text
    assert result.json()["role"] == "user"
    cookies = result.headers.get_list("set-cookie")
    session = next(cookie for cookie in cookies if cookie.startswith(SESSION_COOKIE))
    assert all(
        attribute in session.lower()
        for attribute in ("httponly", "secure", "samesite=lax", "path=/")
    )
    return {"X-CSRF-Token": result.json()["csrf_token"]}


def upload(browser, csrf, *, data=PDF, **params):
    return browser.post(
        "/documents",
        params={"filename": "report.pdf", **params},
        content=data,
        headers={**csrf, "Content-Type": "application/pdf"},
    )


async def finish_jobs(redis_url):
    worker = Worker(
        [ingest],
        redis_settings=RedisSettings.from_dsn(redis_url),
        queue_name=QUEUE,
        burst=True,
        handle_signals=False,
        on_startup=startup,
        on_shutdown=shutdown,
        max_jobs=1,
        keep_result=0,
        job_serializer=serialize_job,
        job_deserializer=deserialize_job,
    )
    try:
        await worker.async_run()
    finally:
        # arq's signal-based close path uses SIGUSR1, which Windows lacks.
        await shutdown(worker.ctx)
        await worker.pool.aclose(close_connection_pool=True)


def question_events(response):
    assert response.status_code == 200 and response.headers["content-type"].startswith(
        "text/event-stream"
    )
    return [
        (event.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
        for block in response.text.strip().split("\n\n")
        if block.startswith("event: ")
        for event, data in [block.split("\n", 1)]
    ]


def test_upload_answer_history_and_cross_user_denials(settings, engine):
    with client(settings, engine) as alice, client(settings, engine) as bob:
        alice_token, bob_token = sign_in(alice), sign_in(bob)
        first = upload(alice, alice_token, version="2025-02 approved")
        assert first.status_code == 202, first.text
        job = first.json()["job_id"]
        assert (
            upload(alice, alice_token, version="2025-02 approved").json()["job_id"]
            == job
        )
        assert alice.get(f"/jobs/{job}").json()["status"] == "queued"
        assert bob.get(f"/jobs/{job}").status_code == 404
        asyncio.run(finish_jobs(settings.redis_url))

        completed = alice.get(f"/jobs/{job}").json()
        assert completed["status"] == "succeeded", completed
        document, version = completed["document_id"], completed["result_version_id"]
        assert alice.get("/documents").json()[0]["id"] == document
        assert (
            alice.get(f"/documents/{document}/versions").json()[0]["version"]["date"]
            == "2025-02"
        )
        pdf_url = f"/documents/{document}/versions/{version}/pdf"
        assert alice.get(pdf_url).content == PDF
        assert bob.get("/documents").json() == []
        assert bob.get(pdf_url).status_code == 404
        assert (
            bob.delete(f"/documents/{document}", headers=bob_token).status_code == 404
        )
        assert upload(bob, bob_token, document_id=document).status_code == 404

        payload = {"question": QUESTION, "version_ids": [version]}
        denied = bob.post("/ask", headers=bob_token, json=payload)
        assert denied.status_code == 404
        response = alice.post("/ask", headers=alice_token, json=payload)
        events = question_events(response)
        assert events[0][0] == "start" and events[-1][0] == "answer"
        final = events[-1][1]
        assert len(events[1:-1]) > 1 and all(
            kind == "token" for kind, _ in events[1:-1]
        )
        assert "".join(data["text"] for _, data in events[1:-1]) == final["answer"]
        assert final["citations"] and not final["abstained"]
        assert all(
            citation["document_id"] == version and citation["pages"]
            for citation in final["citations"]
        )
        chat = final["chat_id"]
        assert alice.get("/chats").json()[0]["id"] == chat
        history = alice.get(f"/chats/{chat}/messages").json()
        assert [message["role"] for message in history] == ["user", "assistant"]
        assert history[-1]["citations"] == final["citations"]
        assert bob.get(f"/chats/{chat}/messages").status_code == 404
        limited = alice.post("/ask", headers=alice_token, json=payload)
        assert (
            limited.status_code == 429
            and limited.json()["error"]["code"] == "daily_quota"
        )
        assert (
            alice.delete(f"/documents/{document}", headers=alice_token).status_code
            == 204
        )
        assert alice.get(pdf_url).status_code == 404
        bad = alice.post(
            "/documents?filename=broken.pdf",
            headers={**alice_token, "Content-Type": "application/pdf"},
            content=b"%PDF-1.7\nbroken",
        )
        assert bad.status_code == 202
        asyncio.run(finish_jobs(settings.redis_url))
        failed = alice.get(f"/jobs/{bad.json()['job_id']}").json()
        assert failed["status"] == "failed" and failed["error_code"] == "invalid_pdf"


def fail_upload(alice, token, code):
    """Upload a PDF and fail its job with ``code``, as the worker would."""
    job = UUID(upload(alice, token).json()["job_id"])
    owner = UUID(alice.get("/auth/me").json()["user_id"])
    alice.app.state.jobs.claim(owner, job)
    alice.app.state.jobs.fail(owner, job, code)
    return job, owner


def test_a_timed_out_upload_can_be_retried_by_its_owner_only(settings, engine):
    with client(settings, engine) as alice, client(settings, engine) as bob:
        alice_token, bob_token = sign_in(alice), sign_in(bob)
        job, _ = fail_upload(alice, alice_token, "job_timeout")
        failed = alice.get(f"/jobs/{job}").json()
        assert failed["status"] == "failed" and failed["can_retry"] is True
        assert bob.post(f"/jobs/{job}/retry", headers=bob_token).status_code == 409

        assert alice.post(f"/jobs/{job}/retry", headers=alice_token).status_code == 202
        queued = alice.get(f"/jobs/{job}").json()
        assert (
            queued["status"] == "queued"
            and queued["error_code"] is None
            and not queued["can_retry"]
        )
        asyncio.run(finish_jobs(settings.redis_url))
        assert alice.get(f"/jobs/{job}").json()["status"] == "succeeded"


def test_other_failures_cannot_be_retried(settings, engine):
    with client(settings, engine) as alice:
        token = sign_in(alice)
        job, _ = fail_upload(alice, token, "invalid_pdf")
        assert alice.get(f"/jobs/{job}").json()["can_retry"] is False
        rejected = alice.post(f"/jobs/{job}/retry", headers=token)
        assert (
            rejected.status_code == 409
            and rejected.json()["error"]["code"] == "not_retryable"
        )


def test_uploading_the_same_file_again_retries_a_failed_upload(settings, engine):
    with client(settings, engine) as alice:
        token = sign_in(alice)
        job, _ = fail_upload(alice, token, "worker_failed")
        assert UUID(upload(alice, token).json()["job_id"]) == job
        assert alice.get(f"/jobs/{job}").json()["status"] == "queued"


def test_a_failed_upload_keeps_its_pdf_for_a_day_only(settings, engine):
    with client(settings, engine) as alice:
        token = sign_in(alice)
        job, owner = fail_upload(alice, token, "job_timeout")
        with tenant_transaction(engine, owner) as conn:
            conn.execute(
                jobs.update()
                .where(jobs.c.id == job)
                .values(updated_at=func.now() - RETRY_WINDOW * 2)
            )
        assert (
            upload(alice, token, version="v2").status_code == 202
        )  # any new upload clears old PDFs
        assert alice.get(f"/jobs/{job}").json()["can_retry"] is False


def test_answer_cache_isolated_and_invalidated_at_commit(settings, engine, monkeypatch):
    settings = replace(settings, daily_questions=12)
    with client(settings, engine) as alice, client(settings, engine) as bob:
        a_token, b_token = sign_in(alice), sign_in(bob)
        a_job = upload(alice, a_token).json()["job_id"]
        b_job = upload(bob, b_token).json()["job_id"]
        asyncio.run(finish_jobs(settings.redis_url))
        a_version = alice.get(f"/jobs/{a_job}").json()["result_version_id"]
        b_version = bob.get(f"/jobs/{b_job}").json()["result_version_id"]
        state = alice.app.state
        ask_library = state.library.ask
        calls = []

        def counted(*args, **kwargs):
            calls.append(kwargs["turns"])
            return ask_library(*args, **kwargs)

        monkeypatch.setattr(state.library, "ask", counted)

        def ask(browser, token, version, *, chat_id=None):
            events = question_events(
                browser.post(
                    "/ask",
                    headers=token,
                    json={
                        "question": QUESTION,
                        "version_ids": [version],
                        "chat_id": chat_id,
                    },
                )
            )
            assert events[-1][0] == "answer"
            return events[-1][1]

        original = ask(alice, a_token, a_version)
        cached = ask(alice, a_token, a_version)
        assert len(calls) == 1 and original["chat_id"] != cached["chat_id"]
        assert original["citations"] == cached["citations"]
        assert (
            alice.get(f"/chats/{cached['chat_id']}/messages").json()[-1]["content"]
            == cached["answer"]
        )
        assert (
            alice.post(
                "/ask",
                headers=a_token,
                json={"question": QUESTION, "version_ids": [b_version]},
            ).status_code
            == 404
        )
        assert ask(bob, b_token, b_version)["citations"][0]["document_id"] == b_version
        assert ask(alice, a_token, a_version, chat_id=original["chat_id"])["citations"]
        assert len(calls) == 2 and calls[-1]

        new_job = upload(
            alice, a_token, data=PDF + b"\n% different source", filename="second.pdf"
        ).json()["job_id"]
        ask(alice, a_token, a_version)
        assert len(calls) == 2
        asyncio.run(finish_jobs(settings.redis_url))
        added = alice.get(f"/jobs/{new_job}").json()
        assert added["status"] == "succeeded"
        ask(alice, a_token, a_version)
        assert len(calls) == 3
        assert (
            alice.delete(
                f"/documents/{added['document_id']}", headers=a_token
            ).status_code
            == 204
        )
        ask(alice, a_token, a_version)
        assert len(calls) == 4

        redis_get, redis_set = state.redis.get, state.redis.set

        async def broken_get(key, *args, **kwargs):
            if key.startswith("rag:answer:"):
                raise RedisError("cache read unavailable")
            return await redis_get(key, *args, **kwargs)

        async def broken_set(key, *args, **kwargs):
            if key.startswith("rag:answer:"):
                raise RedisError("cache write unavailable")
            return await redis_set(key, *args, **kwargs)

        monkeypatch.setattr(state.redis, "get", broken_get)
        monkeypatch.setattr(state.redis, "set", broken_set)
        assert ask(alice, a_token, a_version)["answer"] == original["answer"]
        assert len(calls) == 5
        metrics = alice.get("/metrics").text
        assert "rag_ask_first_token_seconds_count 7.0" in metrics
        assert "rag_ask_latency_seconds_count 7.0" in metrics
        assert 'rag_ask_latency_quantile_seconds{quantile="0.5"}' in metrics
        assert 'rag_ask_latency_quantile_seconds{quantile="0.95"}' in metrics


def test_deleted_source_is_never_streamed_or_saved(settings, engine, monkeypatch):
    with client(settings, engine) as browser:
        token = sign_in(browser)
        job = upload(browser, token).json()["job_id"]
        asyncio.run(finish_jobs(settings.redis_url))
        stored = browser.get(f"/jobs/{job}").json()
        library = browser.app.state.library
        ask = library.ask

        def delete_before_release(owner, *args, **kwargs):
            result = ask(owner, *args, **kwargs)
            library.delete_document(owner, UUID(stored["document_id"]))
            return result

        monkeypatch.setattr(library, "ask", delete_before_release)
        events = question_events(
            browser.post(
                "/ask",
                headers=token,
                json={
                    "question": QUESTION,
                    "version_ids": [stored["result_version_id"]],
                },
            )
        )
        assert [kind for kind, _ in events] == ["start", "error"]
        assert events[-1][1]["error"]["code"] == "not_found"
        assert browser.get("/chats").json() == []


def test_csrf_origin_password_hash_and_session_revocation(settings, engine):
    settings = replace(settings, cors_origins=("https://frontend.example",))
    with client(settings, engine) as browser:
        assert browser.get("/auth/me").status_code == 401
        denied = browser.post(
            "/auth/login", headers={"Origin": "https://foreign.example"}, json={}
        )
        assert denied.status_code == 403
        csrf = sign_in(browser)
        user = browser.get("/auth/me").json()
        with engine.connect() as conn:
            stored = conn.scalar(
                select(users.c.password_hash).where(users.c.id == user["user_id"])
            )
        assert stored.startswith("$argon2id$")
        assert (
            "Invalid email or password."
            in browser.post(
                "/auth/login",
                json={"email": f"{uuid4().hex}@example.test", "password": PASSWORD},
            ).text
        )
        assert browser.post("/auth/logout").status_code == 403
        assert (
            browser.post("/auth/logout", headers={"X-CSRF-Token": "wrong"}).status_code
            == 403
        )
        original = browser.cookies.get(SESSION_COOKIE)
        assert browser.post("/auth/logout", headers=csrf).status_code == 204
        assert (
            browser.get(
                "/auth/me", headers={"Cookie": f"{SESSION_COOKIE}={original}"}
            ).status_code
            == 401
        )

        preflight = browser.options(
            "/auth/login",
            headers={
                "Origin": "https://frontend.example",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert (
            preflight.headers["access-control-allow-origin"]
            == "https://frontend.example"
        )
        rejected = browser.options(
            "/auth/login",
            headers={
                "Origin": "https://foreign.example",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert (
            rejected.status_code == 400
            and rejected.json()["error"]["code"] == "cors_denied"
        )
        assert browser.get("/health").status_code == 200
        assert browser.get("/ready").json()["checks"] == {
            "database": True,
            "redis": True,
            "llm": True,
        }
        assert "rag_http_requests_total" in browser.get("/metrics").text


def test_upload_quotas_types_and_question_length(settings, engine):
    with client(
        replace(settings, storage_bytes=len(PDF) - 1, max_question_chars=10), engine
    ) as browser:
        csrf = sign_in(browser)
        assert upload(browser, csrf).json()["error"]["code"] == "storage_quota"
        assert (
            browser.post(
                "/documents?filename=junk.pdf", headers=csrf, content=PDF
            ).status_code
            == 415
        )
        invalid = browser.post(
            "/documents?filename=junk.pdf",
            content=b"not a PDF",
            headers={**csrf, "Content-Type": "application/pdf"},
        )
        assert (
            invalid.status_code == 422
            and invalid.json()["error"]["code"] == "invalid_pdf"
        )
        question = {"question": QUESTION, "version_ids": [str(uuid4())]}
        result = browser.post("/ask", headers=csrf, json=question)
        assert (
            result.status_code == 422
            and result.json()["error"]["code"] == "invalid_question"
        )


def test_login_rate_limit_counts_failed_attempts(settings, engine):
    with client(settings, engine) as browser:
        credentials = {"email": f"{uuid4().hex}@example.test", "password": PASSWORD}
        for _ in range(8):
            assert browser.post("/auth/login", json=credentials).status_code == 401
        blocked = browser.post("/auth/login", json=credentials)
        assert (
            blocked.status_code == 429
            and blocked.json()["error"]["code"] == "rate_limited"
        )


def test_dead_database_has_clean_errors(settings):
    with socket.socket() as unavailable:
        unavailable.bind(("127.0.0.1", 0))
        url = f"postgresql+psycopg://test:unused@127.0.0.1:{unavailable.getsockname()[1]}/postgres"
        with client(replace(settings, database_url=url)) as browser:
            assert browser.get("/health").status_code == 200
            ready = browser.get("/ready")
            assert (
                ready.status_code == 503 and ready.json()["checks"]["database"] is False
            )
            response = browser.post(
                "/auth/login",
                json={"email": f"{uuid4().hex}@example.test", "password": PASSWORD},
            )
            assert response.status_code == 503
            error = response.json()["error"]
            assert error["code"] == "storage_unavailable"
            assert error["request_id"] == response.headers["X-Request-ID"]
            assert "127.0.0.1" not in response.text


def test_remote_backend_retries_transient_error():
    calls = []

    def handle(request):
        if request.url.path.endswith("/models"):
            return httpx.Response(
                200, json={"data": [{"id": "local-model", "object": "model"}]}
            )
        calls.append(json.loads(request.content))
        if len(calls) == 1:
            return httpx.Response(429, json={"error": {"message": "busy"}})
        return completion_stream()

    backend = RemoteBackend(
        GenerationConfig(model_id="local-model", call_timeout_s=5),
        "http://model/v1",
        "local",
    )
    backend.client.close()
    with OpenAI(
        base_url="http://model/v1",
        api_key="local",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handle)),
    ) as mock:
        backend.client = mock
        assert backend.ready()
        assert backend.generate("system", "prompt") == "answer"
    assert len(calls) == 2 and calls[-1]["messages"][0]["content"] == "system"
    assert all(call["stream"] for call in calls)


def completion_stream(*, complete=True):
    frames = []
    for text, finish in [("ans", None), ("wer", None), (None, "stop")][
        : 3 if complete else 2
    ]:
        payload = {
            "id": "reply",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": "local-model",
            "choices": [
                {"index": 0, "finish_reason": finish, "delta": {"content": text}}
            ],
        }
        frames.append(f"data: {json.dumps(payload)}\n\n")
    return httpx.Response(
        200,
        headers={"Content-Type": "text/event-stream"},
        text="".join(frames) + "data: [DONE]\n\n",
    )


def test_remote_backend_never_returns_a_partial_answer():
    backend = RemoteBackend(
        GenerationConfig(model_id="local-model"), "http://model/v1", "local"
    )
    backend.client.close()
    with OpenAI(
        base_url="http://model/v1",
        api_key="local",
        max_retries=0,
        http_client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: completion_stream(complete=False)
            ),
        ),
    ) as mock:
        backend.client = mock
        with pytest.raises(GenerationError, match="complete answer"):
            backend.generate("system", "prompt")


PNG = b"\x89PNG\r\n\x1a\n" + b"pixels"


def backend_with(handler):
    backend = RemoteBackend(
        GenerationConfig(model_id="local-model"), "http://model/v1", "local"
    )
    backend.client.close()
    backend.client = OpenAI(
        base_url="http://model/v1",
        api_key="local",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    return backend


def test_remote_backend_text_call_keeps_a_plain_string_message():
    calls = []

    def handle(request):
        calls.append(json.loads(request.content))
        return completion_stream()

    assert backend_with(handle).generate("system", "prompt") == "answer"
    assert calls[0]["messages"][1] == {"role": "user", "content": "prompt"}


@pytest.mark.parametrize(
    ("image", "mime"), [(PNG, "image/png"), (b"\xff\xd8\xff\xe0jpeg", "image/jpeg")]
)
def test_remote_backend_sends_an_image_as_a_base64_data_url(image, mime):
    calls = []

    def handle(request):
        calls.append(json.loads(request.content))
        return completion_stream()

    assert backend_with(handle).generate("system", "describe", image=image) == "answer"
    text, picture = calls[0]["messages"][1]["content"]
    assert text == {"type": "text", "text": "describe"}
    assert (
        picture["image_url"]["url"]
        == f"data:{mime};base64,{base64.b64encode(image).decode()}"
    )


@pytest.mark.parametrize("image", [b"", b"GIF89a-not-supported"])
def test_remote_backend_rejects_an_unsupported_image_before_any_request(image):
    def handle(request):
        raise AssertionError("no request expected")

    with pytest.raises(GenerationError, match="PNG or JPEG"):
        backend_with(handle).generate("system", "describe", image=image)


def test_remote_backend_does_not_retry_when_the_server_rejects_an_image():
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(400, json={"error": {"message": "model has no vision"}})

    with pytest.raises(GenerationError, match="could not answer"):
        backend_with(handle).generate("system", "describe", image=PNG)
    assert len(calls) == 1


def test_worker_terminates_a_job_that_exceeds_its_deadline(monkeypatch):
    owner, job = uuid4(), uuid4()
    failed, stopped = [], []

    async def scenario():
        process = object()

        async def stall(ingester, *_):
            ingester.process = process
            await asyncio.Event().wait()

        async def stop(child):
            stopped.append(child)

        monkeypatch.setattr(ingestion_worker, "_run_job", stall)
        monkeypatch.setattr(ingestion_worker, "_stop", stop)
        uploads = SimpleNamespace(
            claim=lambda *_: True,
            fail=lambda *args: failed.append(args),
            job_timeout_s=0.01,
        )
        ingester = ingestion_worker.IngestionProcess()
        ctx = {"uploads": uploads, "ingester": ingester}
        await ingest(ctx, str(owner), str(job))
        assert stopped == [process]
        assert ingester.process is None

    asyncio.run(scenario())
    assert failed == [(owner, job, "job_timeout")]


def test_worker_reuses_one_ingester_for_two_uploads(settings, engine, monkeypatch):
    published = []
    spawn = asyncio.create_subprocess_exec

    async def tracked(*args, **kwargs):
        process = await spawn(*args, **kwargs)
        published.append(process)
        return process

    monkeypatch.setattr(ingestion_worker.asyncio, "create_subprocess_exec", tracked)
    monkeypatch.setenv("WORKER_EMBEDDING_BATCH_SIZE", "1")
    with client(settings, engine) as alice, client(settings, engine) as bob:
        first = upload(alice, sign_in(alice))
        second = bob.post(
            "/documents?filename=second.pdf",
            content=pdf_fixtures.hyphenation_pdf(),
            headers={**sign_in(bob), "Content-Type": "application/pdf"},
        )
        assert first.status_code == second.status_code == 202
        asyncio.run(finish_jobs(settings.redis_url))
        assert (
            alice.get(f"/jobs/{first.json()['job_id']}").json()["status"] == "succeeded"
        )
        assert (
            bob.get(f"/jobs/{second.json()['job_id']}").json()["status"] == "succeeded"
        )
        assert alice.get(f"/jobs/{second.json()['job_id']}").status_code == 404
        assert [doc["name"] for doc in alice.get("/documents").json()] == ["report.pdf"]
        assert [doc["name"] for doc in bob.get("/documents").json()] == ["second.pdf"]
    assert len(published) == 1 and published[0].returncode == 0


def test_library_marks_only_a_clearly_newer_version(settings, engine):
    with client(settings, engine) as browser:
        sign_in(browser)
        owner = UUID(browser.get("/auth/me").json()["user_id"])
        library = browser.app.state.library
        first = library.ingest(owner, PDF, "report.pdf", version="2025")
        same = {"document_id": first.document_id}
        library.ingest(owner, PDF + b"\n", "report.pdf", version="2025-06", **same)
        # "2025" and "2025-06" cannot be ordered, so neither is marked.
        assert ">Newest<" not in browser.get("/fragments/documents").text
        library.ingest(owner, PDF + b"\n\n", "report.pdf", version="2026", **same)
        page = browser.get("/fragments/documents").text
        assert page.count(">Newest<") == 1 and 'data-versions="3"' in page


def test_web_pages_use_saved_passages_and_escape_stored_content(settings, engine):
    with client(settings, engine) as browser, client(settings, engine) as other:
        login = browser.get("/")
        assert str(login.url).endswith("/login")
        assert "script-src 'self'" in login.headers["content-security-policy"]
        assert browser.get("/assets/htmx-2.0.11.min.js").status_code == 200
        assert browser.get("/register").status_code == 200
        csrf = sign_in(browser)
        sign_in(other)
        owner = UUID(browser.get("/auth/me").json()["user_id"])
        dangerous = "<img src=x onerror=alert(1)>"
        version = browser.app.state.library.ingest(owner, PDF, dangerous + ".pdf")
        library = browser.get("/library")
        assert library.status_code == 200 and "Upload progress" in library.text
        assert "&lt;img src=x onerror=alert(1)&gt;.pdf" in library.text
        assert f"{(len(PDF) + 1023) // 1024} KB" in library.text
        assert (
            dangerous not in library.text
            and dangerous not in other.get("/library").text
        )
        assert (
            browser.get(
                "/fragments/uploads", headers={"HX-Request": "true"}
            ).status_code
            == 200
        )
        response = browser.post(
            "/ask",
            headers=csrf,
            json={"question": QUESTION, "version_ids": [str(version.id)]},
        )
        answer = [
            json.loads(line[6:])
            for line in response.text.splitlines()
            if line.startswith("data: ")
        ][-1]
        citation = answer["citations"][0]
        page = citation["pages"][0]
        url = f"/citations/{version.id}/{citation['chunk_id']}/pages/{page}"
        viewer = browser.get(url)
        assert viewer.status_code == 200
        assert "with the cited text highlighted" in viewer.text
        assert (
            "data:image/png;base64," in viewer.text and f"#page={page}" in viewer.text
        )
        assert other.get(url).status_code == 404
        assert browser.get(url.rsplit("/", 1)[0] + "/999").status_code == 404
        assert (
            browser.get(f"/citations/{version.id}/foreign/pages/{page}").status_code
            == 404
        )

        chat_id = UUID(answer["chat_id"])
        browser.app.state.history.save(
            owner,
            chat_id,
            "Another question",
            dangerous,
            [],
            version_ids=(version.id,),
            new=False,
            request_id=uuid4().hex,
        )
        saved = browser.get(f"/chat?chat_id={chat_id}")
        assert (
            "&lt;img src=x onerror=alert(1)&gt;" in saved.text
            and dangerous not in saved.text
        )
        assert f"Page {page}</a>" in saved.text
        assert other.get(f"/chat?chat_id={chat_id}").status_code == 404


def test_chat_fragments_serve_the_owner_only_and_old_answers_are_marked_for_rendering(
    settings, engine
):
    with client(settings, engine) as browser, client(settings, engine) as other:
        assert (
            browser.get("/fragments/sources", headers={"HX-Request": "true"}).headers[
                "HX-Redirect"
            ]
            == "/login"
        )
        assert (
            browser.get("/fragments/sources", follow_redirects=False).status_code == 303
        )
        csrf = sign_in(browser)
        sign_in(other)
        owner = UUID(browser.get("/auth/me").json()["user_id"])
        version = browser.app.state.library.ingest(owner, PDF, "report.pdf")
        sources = browser.get(
            "/fragments/sources", params={"selected": str(version.id)}
        )
        assert (
            sources.status_code == 200
            and f'value="{version.id}"' in sources.text
            and "checked" in sources.text
        )
        assert str(version.id) not in other.get("/fragments/sources").text
        response = browser.post(
            "/ask",
            headers=csrf,
            json={"question": QUESTION, "version_ids": [str(version.id)]},
        )
        answer = question_events(response)[-1][1]
        citation = answer["citations"][0]
        path = f"{version.id}/{citation['chunk_id']}/pages/{citation['pages'][0]}"
        panel = browser.get(f"/fragments/citations/{path}")
        assert (
            panel.status_code == 200
            and "<html" not in panel.text
            and "Cited passage" in panel.text
        )
        assert (
            "with the cited text highlighted" in panel.text
            and "Open in new tab" in panel.text
        )
        assert other.get(f"/fragments/citations/{path}").status_code == 404
        assert (
            browser.get(
                f"/fragments/citations/{version.id}/foreign/pages/1"
            ).status_code
            == 404
        )
        chat = browser.get(f"/chat?chat_id={answer['chat_id']}")
        assert "data-render" in chat.text and "data-marker=" in chat.text


def ticked_sources(page):
    return set(
        re.findall(r'value="([^"]+)" form="question-form"[^>]*checked', page.text)
    )


def ingest_as_new_document(browser, owner, name):
    # Identical bytes would return the version already stored, so a PDF comment tells them apart.
    return str(
        browser.app.state.library.ingest(owner, PDF + f"\n%{name}".encode(), name).id
    )


def test_reopened_chat_ticks_only_the_sources_of_its_last_question(settings, engine):
    settings = replace(settings, daily_questions=2)
    with client(settings, engine) as browser, client(settings, engine) as other:
        csrf = sign_in(browser)
        sign_in(other)
        owner = UUID(browser.get("/auth/me").json()["user_id"])
        first, second = (
            ingest_as_new_document(browser, owner, name)
            for name in ("report.pdf", "other.pdf")
        )
        assert first != second
        assert ticked_sources(browser.get("/chat")) == {first, second}
        chat_id = None
        for version in (first, second):
            question = {
                "question": QUESTION,
                "version_ids": [version],
                "chat_id": chat_id,
            }
            chat_id = question_events(
                browser.post("/ask", headers=csrf, json=question)
            )[-1][1]["chat_id"]
            assert ticked_sources(browser.get(f"/chat?chat_id={chat_id}")) == {version}
        assert other.get(f"/chat?chat_id={chat_id}").status_code == 404


def test_new_chat_ticks_only_the_twenty_newest_documents(settings, engine):
    with client(settings, engine) as browser:
        sign_in(browser)
        owner = UUID(browser.get("/auth/me").json()["user_id"])
        versions = [
            ingest_as_new_document(browser, owner, f"report-{number}.pdf")
            for number in range(21)
        ]
        assert len(set(versions)) == 21
        assert ticked_sources(browser.get("/chat")) == set(versions[1:])


def test_thumbs_rating_is_tied_to_the_request_and_its_owner(settings, engine):
    with client(settings, engine) as alice, client(settings, engine) as bob:
        alice_token, bob_token = sign_in(alice), sign_in(bob)
        owner = UUID(alice.get("/auth/me").json()["user_id"])
        version = alice.app.state.library.ingest(owner, PDF, "report.pdf")
        response = alice.post(
            "/ask",
            headers=alice_token,
            json={"question": QUESTION, "version_ids": [str(version.id)]},
        )
        asked_by = response.headers["X-Request-ID"]
        chat = question_events(response)[-1][1]["chat_id"]

        def rate(browser, token, request_id, rating):
            return browser.post(
                "/feedback",
                headers=token,
                json={"request_id": request_id, "rating": rating},
            )

        def saved_rating():
            return alice.get(f"/chats/{chat}/messages").json()[-1]["rating"]

        assert saved_rating() is None
        assert (
            rate(alice, alice_token, asked_by, "up").status_code == 204
            and saved_rating() == "up"
        )
        assert (
            rate(alice, alice_token, asked_by, "down").status_code == 204
            and saved_rating() == "down"
        )
        assert (
            f'data-request-id="{asked_by}"' in alice.get(f"/chat?chat_id={chat}").text
        )
        assert rate(bob, bob_token, asked_by, "up").status_code == 404
        assert rate(alice, alice_token, uuid4().hex, "up").status_code == 404
        for bad in (
            {"request_id": asked_by, "rating": "meh"},
            {"request_id": "not-an-id", "rating": "up"},
            {},
        ):
            assert (
                alice.post("/feedback", headers=alice_token, json=bad).status_code
                == 422
            )
        assert (
            alice.post(
                "/feedback", json={"request_id": asked_by, "rating": "up"}
            ).status_code
            == 403
        )
        assert saved_rating() == "down"


def test_configured_reranker_floor_applies_to_an_existing_index(
    settings, engine, monkeypatch
):
    with client(settings, engine) as browser:
        csrf = sign_in(browser)
        owner = UUID(browser.get("/auth/me").json()["user_id"])
        version = browser.app.state.library.ingest(owner, PDF, "report.pdf")
        question = {"question": QUESTION, "version_ids": [str(version.id)]}
        first = question_events(browser.post("/ask", headers=csrf, json=question))[-1][
            1
        ]
        assert first["citations"] and not first["abstained"]

        monkeypatch.setenv("RAG_RERANKER_MIN_SCORE", "2")
        with client(Settings.from_env(), engine) as strict:
            strict.cookies.update(browser.cookies)
            response = strict.post("/ask", headers=csrf, json=question)
            assert response.status_code == 200 and "event: answer" in response.text
            reply = [
                json.loads(line[6:])
                for line in response.text.splitlines()
                if line.startswith("data: ")
            ][-1]
            assert reply["abstained"] and reply["answer"] == ABSTENTION_SENTENCE
            assert reply["citations"] == []


def test_seed_demo_signs_in_and_uploads_with_headers_alone(settings, engine):
    with client(settings, engine) as seeding, client(settings, engine) as fresh:
        headers = seed_demo.sign_in(seeding, f"{uuid4().hex}@example.test", PASSWORD)
        assert fresh.get("/auth/me", headers=headers).status_code == 200
        assert upload(fresh, headers).status_code == 202
