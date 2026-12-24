"""Rejected PDFs get a stable error code and a clear reason (DD-100, DD-101, DD-126)."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from src.api.errors import public_error
from src.api.ingest_job import _process_job
from src.errors import (
    EmptyDocumentError,
    EncryptedPDFError,
    IngestionError,
    NotEnglishError,
    ScannedPDFError,
)


class FakeService:
    def __init__(self, error: Exception) -> None:
        self.error, self.failed = error, []

    def process(self, owner, job_id) -> None:
        raise self.error

    def fail(self, owner, job_id, code) -> None:
        self.failed.append(code)


REJECTIONS = [
    (ScannedPDFError("scan"), "scanned_pdf"),
    (NotEnglishError("de"), "not_english"),
    (EncryptedPDFError("locked"), "encrypted_pdf"),
    (EmptyDocumentError("blank"), "no_text_pdf"),
    (IngestionError("bad"), "invalid_pdf"),
]


@pytest.mark.parametrize(("error", "code"), REJECTIONS)
def test_the_worker_stores_the_error_code(error, code):
    service = FakeService(error)
    assert _process_job(service, uuid4(), uuid4()) == 0
    assert service.failed == [code]


@pytest.mark.parametrize(("error", "code"), REJECTIONS)
def test_the_api_reports_the_error_as_422(error, code):
    public = public_error(error)
    assert (public.status, public.code) == (422, code)


@pytest.mark.parametrize("page", ["static/app.js", "templates/uploads.html"])
@pytest.mark.parametrize(("error", "code"), REJECTIONS)
def test_both_upload_lists_show_the_same_reason(page, error, code):
    text = (Path("src/web") / page).read_text(encoding="utf-8")
    assert code in text and str(public_error(error)) in text
