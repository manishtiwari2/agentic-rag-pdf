"""Small, authenticated smoke load for a disposable local Compose stack."""

import json
import logging
from functools import cache
from secrets import token_urlsafe
from urllib.parse import urlsplit
from uuid import uuid4

from gevent import sleep
from locust import HttpUser, between, events, task
from locust.exception import StopUser

from tests.pdf_fixtures import structured_pdf

logger = logging.getLogger(__name__)
SESSION_COOKIE = "__Host-rag_session"
QUESTION = "What recall did the hybrid system achieve?"
REQUEST_TIMEOUT = (3, 15)


@cache
def sample_pdf():
    return structured_pdf()


def json_object(text):
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def cited_answer(stream):
    for block in stream.split("\n\n"):
        event, _, data = block.partition("\n")
        if event == "event: error":
            return False
        if event == "event: answer" and data.startswith("data: "):
            answer = json_object(data[6:])
            return bool(
                answer.get("answer")
                and answer.get("citations")
                and answer.get("abstained") is False
            )
    return False


class LocalRagUser(HttpUser):
    host = "http://localhost:8000"
    wait_time = between(6, 8)

    def on_start(self):
        target = urlsplit(self.host)
        if target.scheme not in {"http", "https"} or target.hostname not in {
            "localhost",
            "127.0.0.1",
            "::1",
        }:
            logger.error("Use a loopback URL for the disposable Compose stack.")
            self.environment.process_exit_code = 1
            raise StopUser()

        credentials = {
            "email": f"load-{uuid4().hex}@example.test",
            "password": token_urlsafe(24),
        }
        self.setup_request("/auth/register", 201, "status", json=credentials)
        csrf = self.setup_request("/auth/login", 200, "csrf_token", json=credentials)
        session = self.client.cookies.get(SESSION_COOKIE)
        if not session:
            logger.error("Login did not return the session cookie.")
            self.environment.process_exit_code = 1
            raise StopUser()
        # Forward the Secure cookie explicitly for the localhost HTTP smoke.
        self.client.headers.update(
            {"Cookie": f"{SESSION_COOKIE}={session}", "X-CSRF-Token": csrf}
        )

        job = self.setup_request(
            "/documents",
            202,
            "job_id",
            params={"filename": "locust-smoke.pdf"},
            headers={"Content-Type": "application/pdf"},
            data=sample_pdf(),
        )
        self.version = self.wait_for_upload(job)

    def setup_request(self, path, status, field, **kwargs):
        with self.client.post(
            path,
            catch_response=True,
            allow_redirects=False,
            timeout=REQUEST_TIMEOUT,
            **kwargs,
        ) as response:
            value = json_object(response.text).get(field)
            if response.status_code == status and isinstance(value, str) and value:
                return value
            response.failure(f"Expected HTTP {status} and a {field} in the response.")
        raise StopUser()

    def wait_for_upload(self, job):
        for attempt in range(20):
            with self.client.get(
                f"/jobs/{job}",
                name="/jobs/{id}",
                catch_response=True,
                allow_redirects=False,
                timeout=REQUEST_TIMEOUT,
            ) as response:
                payload = json_object(response.text)
                state, version = payload.get("status"), payload.get("result_version_id")
                if response.status_code == 200 and state == "succeeded" and version:
                    return version
                if (
                    response.status_code != 200
                    or state not in {"queued", "running"}
                    or attempt == 19
                ):
                    response.failure("The sample PDF did not finish indexing.")
                    break
            sleep(0.5)
        raise StopUser()

    @task
    def read_and_ask(self):
        with self.client.get(
            "/library",
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(
                    f"Expected the authenticated library (HTTP {response.status_code})."
                )
        with self.client.post(
            "/ask",
            json={"question": QUESTION, "version_ids": [self.version]},
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
            catch_response=True,
        ) as response:
            if response.status_code != 200 or not cited_answer(response.text):
                response.failure(
                    f"Expected a cited answer event from /ask (HTTP {response.status_code})."
                )


@events.quitting.add_listener
def require_questions(environment, **kwargs):
    if environment.runner and not environment.stats.get("/ask", "POST").num_requests:
        logger.error("The run completed without exercising /ask.")
        environment.process_exit_code = 1
