"""The stream read timeout shares the model and question deadlines."""

import httpx
import pytest

from src.deadlines import run_question
from src.errors import GenerationError
from tests.test_api import backend_with, completion_stream


def test_remote_backend_allows_a_slow_first_token_within_the_call_budget():
    timeouts = []

    def handle(request):
        timeout = request.extensions["timeout"]
        timeouts.append(timeout)
        if timeout["read"] < 25:
            raise httpx.ReadTimeout("First token takes 25 seconds")
        return completion_stream()

    backend = backend_with(handle)
    with backend.client:
        assert backend.generate("system", "prompt") == "answer"
    assert len(timeouts) == 1
    assert 25 < timeouts[0]["read"] <= 60
    assert timeouts[0]["connect"] <= 20


def test_remote_backend_read_timeout_respects_a_shorter_question_deadline():
    timeouts = []

    def handle(request):
        timeouts.append(request.extensions["timeout"])
        raise httpx.ReadTimeout("First token takes 25 seconds")

    backend = backend_with(handle)
    with backend.client, pytest.raises(GenerationError, match="could not answer"):
        run_question(5, lambda: backend.generate("system", "prompt"))
    assert len(timeouts) == 3
    assert all(0 < timeout["read"] <= 5 for timeout in timeouts)
