"""Stable error names and messages for HTTP and SSE."""

from ..errors import (
    DeadlineExceeded,
    EmptyDocumentError,
    EncryptedPDFError,
    GenerationError,
    IngestionError,
    LibraryItemNotFound,
    NotEnglishError,
    ScannedPDFError,
    StorageError,
)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code = status, code


def public_error(exc: Exception) -> ApiError:
    if isinstance(exc, ApiError):
        return exc
    if isinstance(exc, LibraryItemNotFound):
        return ApiError(404, "not_found", "The requested item does not exist.")
    if isinstance(exc, StorageError):
        return ApiError(503, "storage_unavailable", "The document library is temporarily unavailable.")
    if isinstance(exc, DeadlineExceeded):
        return ApiError(504, "question_timeout", str(exc))
    if isinstance(exc, GenerationError):
        return ApiError(503, "model_unavailable", "The model service could not answer.")
    if isinstance(exc, ScannedPDFError):
        return ApiError(422, "scanned_pdf", "This PDF is a scan. Upload a PDF with selectable text.")
    if isinstance(exc, NotEnglishError):
        return ApiError(422, "not_english", "This PDF is not in English. Only English PDFs are supported.")
    if isinstance(exc, EncryptedPDFError):
        return ApiError(422, "encrypted_pdf", "This PDF is encrypted or has security restrictions. Upload a copy without protection.")
    if isinstance(exc, EmptyDocumentError):
        return ApiError(422, "no_text_pdf", "This PDF has no text to read. It may be blank or only drawings. Upload a PDF with selectable text.")
    if isinstance(exc, IngestionError):
        return ApiError(422, "invalid_pdf", "The PDF could not be accepted.")
    return ApiError(500, "internal_error", "The request could not be completed.")


def error_body(error: ApiError, request_id: str) -> dict:
    return {"error": {"code": error.code, "message": str(error), "request_id": request_id}}
