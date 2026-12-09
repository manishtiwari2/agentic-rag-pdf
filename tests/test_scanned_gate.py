"""Rejected PDFs get a stable error code: `scanned_pdf` (DD-100), `not_english` (DD-101)."""

from __future__ import annotations

from uuid import uuid4

import pytest

from src.api.errors import public_error
from src.api.ingest_job import _process_job
from src.errors import IngestionError, NotEnglishError, ScannedPDFError


class FakeService:
    def __init__(self, error: Exception) -> None:
        self.error, self.failed = error, []

    def process(self, owner, job_id) -> None:
        raise self.error

    def fail(self, owner, job_id, code) -> None:
        self.failed.append(code)


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (ScannedPDFError("scan"), "scanned_pdf"),
        (NotEnglishError("de"), "not_english"),
        (IngestionError("bad"), "invalid_pdf"),
    ],
)
def test_the_worker_stores_the_error_code(error, code):
    service = FakeService(error)
    assert _process_job(service, uuid4(), uuid4()) == 0
    assert service.failed == [code]


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (ScannedPDFError("scan"), "scanned_pdf"),
        (NotEnglishError("de"), "not_english"),
        (IngestionError("bad"), "invalid_pdf"),
    ],
)
def test_the_api_reports_the_error_as_422(error, code):
    public = public_error(error)
    assert (public.status, public.code) == (422, code)
