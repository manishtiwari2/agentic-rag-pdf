"""Explicit failure taxonomy.

ARCHITECTURE.md section 24 requires every component to fail explicitly with an
understandable message rather than returning degraded output. Each error below
carries an actionable remedy in its message, not just a description of what
went wrong.
"""

from __future__ import annotations


class RAGError(Exception):
    """Base class for every error raised by this project."""


# --- ingestion -------------------------------------------------------------


class IngestionError(RAGError):
    """PDF could not be turned into a usable Document."""


class PDFReadError(IngestionError):
    """The file is missing, unreadable, or not a PDF at all."""


class EncryptedPDFError(IngestionError):
    """Encrypted documents must be decrypted before ingestion."""

    @classmethod
    def for_file(cls, name: str) -> "EncryptedPDFError":
        return cls(f"{name} is encrypted. Remove its password and upload a decrypted copy.")


class ScannedPDFError(IngestionError):
    """The PDF carries images but no usable text, even after OCR.

    Raised instead of returning a near-empty Document, because an empty
    document silently produces confident nonsense several layers later. With
    OCR off (the default, DD-100) the file is rejected as a scan; with OCR on
    (DD-067) it means OCR found too little text as well.
    """


class NotEnglishError(IngestionError):
    """The PDF text does not look like English, which is the only language supported (DD-101)."""


class OCRUnavailableError(IngestionError):
    """A page needs OCR, but pytesseract or the Tesseract binary is missing.

    Raised rather than indexing the page as empty (DD-067).
    """


class EmptyDocumentError(IngestionError):
    """The PDF parsed successfully but contains no usable text anywhere."""


# --- chunking --------------------------------------------------------------


class ChunkingError(RAGError):
    """The document could not be turned into retrieval units."""


# --- retrieval -------------------------------------------------------------


class RetrievalError(RAGError):
    """Indexing or search failed."""


class IndexNotBuiltError(RetrievalError):
    """A search was attempted before any document was indexed."""


class EmbeddingError(RetrievalError):
    """The embedding backend could not produce vectors."""


# --- reranking -------------------------------------------------------------


class RerankingError(RAGError):
    """The reranker could not be loaded or could not score the candidates."""


# --- generation ------------------------------------------------------------


class GenerationError(RAGError):
    """The generation backend failed or produced unusable output."""


class DeadlineExceeded(GenerationError):
    """The model call or the whole question reached its wall-clock limit."""


class ModelLoadError(RAGError):
    """A model could not be loaded, typically for memory or licensing reasons."""


class ConfigurationError(RAGError):
    """The configuration is internally inconsistent or violates a hard constraint."""


class StorageError(RAGError):
    """The persistent document library could not complete the operation."""


class LibraryItemNotFound(StorageError):
    """The requested library item is absent from the current owner's library."""


# --- benchmark ---------------------------------------------------------------


class BenchmarkValidationError(RAGError):
    """The benchmark dataset fails a BENCHMARK_SPEC.md section 5.1 rule.

    Raised by callers that must refuse to start a run on an invalid dataset
    rather than produce plausible-looking numbers from a malformed one.
    """
