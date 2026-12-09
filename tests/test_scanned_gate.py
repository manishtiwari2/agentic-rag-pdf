"""A scanned PDF is rejected with the stable error code `scanned_pdf` (DD-100)."""

from __future__ import annotations

from uuid import uuid4

import pytest

from src.api.errors import public_error
from src.api.ingest_job import _process_job
from src.errors import IngestionError, ScannedPDFError


class FakeService:
    def __init__(self, error: Exception) -> None:
        self.error, self.failed = error, []

    def process(self, owner, job_id) -> None:
        raise self.error

    def fail(self, owner, job_id, code) -> None:
        self.failed.append(code)


@pytest.mark.parametrize(
    ("error", "code"),
    [(ScannedPDFError("scan"), "scanned_pdf"), (IngestionError("bad"), "invalid_pdf")],
)
def test_the_worker_stores_the_error_code(error, code):
    service = FakeService(error)
    assert _process_job(service, uuid4(), uuid4()) == 0
    assert service.failed == [code]


def test_the_api_reports_a_scan_as_422_scanned_pdf():
    error = public_error(ScannedPDFError("scan"))
    assert (error.status, error.code) == (422, "scanned_pdf")
    assert public_error(IngestionError("bad")).code == "invalid_pdf"
