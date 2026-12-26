"""Warm the shared model cache before starting the production API and worker."""

from ..ingestion.docling_parser import prefetch_docling
from ..reranking.reranker import build_reranker
from ..retrieval.embeddings import build_embedder
from .settings import Settings


def main() -> None:
    settings = Settings.from_env()
    if settings.offline:
        return
    config = settings.rag_config()
    build_embedder(config.embedding).embed_query("startup")
    if config.uses_reranker:
        build_reranker(config.reranking).score("startup", ["startup"])
    if config.ingestion.parser == "docling":
        # Download the table and layout models now, not inside the first upload job.
        prefetch_docling()


if __name__ == "__main__":
    main()
