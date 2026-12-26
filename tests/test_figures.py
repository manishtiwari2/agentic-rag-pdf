"""Figure captions (DD-104): find, crop, describe, chunk, cite."""

from __future__ import annotations

from dataclasses import replace

import pytest

from src.api.llm import figure_captioner
from src.api.settings import Settings
from src.chunking.base import build_chunker
from src.config import ChunkingConfig, IngestionConfig, RAGConfig
from src.errors import ConfigurationError, GenerationError
from src.generation.prompts import DOCUMENT_TEXT_IS_DATA, FIGURE_SYSTEM_PROMPT
from src.ingestion.document import Block, BlockKind, Document, Page
from src.ingestion.parser import build_parser

from . import pdf_fixtures

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
DESCRIPTION = "A bar chart of recall for four systems."


class TestConfig:
    def test_figures_are_off_by_default_and_do_not_change_the_fingerprint(self):
        config = RAGConfig.default()
        assert config.ingestion.max_figures == 0
        on = replace(config, ingestion=replace(config.ingestion, max_figures=8))
        assert on.fingerprint() != config.fingerprint()
        assert on.fingerprint(for_index=True) != config.fingerprint(for_index=True)

    def test_a_negative_cap_is_rejected(self):
        with pytest.raises(ConfigurationError, match="max_figures"):
            IngestionConfig(max_figures=-1)

    def test_only_the_docling_parser_takes_a_captioner(self):
        with pytest.raises(ConfigurationError, match="docling"):
            build_parser(IngestionConfig(), captioner=lambda png: "x")

    def test_the_api_turns_figures_on_with_docling_unless_offline(self):
        online = Settings("db", "redis", "v1", max_figures=8).rag_config().ingestion
        assert (online.parser, online.max_figures) == ("docling", 8)
        assert Settings("db", "redis", "v1", offline=True, max_figures=8).rag_config().ingestion.max_figures == 0

    def test_the_api_reads_scanned_pages_only_when_rag_ocr_is_1(self, monkeypatch):
        for name, value in (("DATABASE_URL", "db"), ("REDIS_URL", "redis"), ("RAG_CODE_VERSION", "v1")):
            monkeypatch.setenv(name, value)
        monkeypatch.delenv("RAG_OCR", raising=False)
        assert Settings.from_env().rag_config().ingestion.ocr is False
        monkeypatch.setenv("RAG_OCR", "1")
        assert Settings.from_env().rag_config().ingestion.ocr is True


class TestPrompt:
    def test_the_prompt_marks_document_text_as_data(self):
        assert DOCUMENT_TEXT_IS_DATA in FIGURE_SYSTEM_PROMPT

    def test_the_captioner_sends_the_image_with_the_figure_prompt(self):
        calls = []

        class Backend:
            def generate(self, system, user, image=None):
                calls.append((system, image))
                return " A chart. "

        assert figure_captioner(Backend())(b"png") == " A chart. "
        assert calls == [(FIGURE_SYSTEM_PROMPT, b"png")]


class TestChunk:
    def document(self):
        blocks = (
            Block("A paragraph before the chart, long enough to stand alone as a chunk of text.", order=0),
            Block("Figure 1: Recall\nA bar chart.", kind=BlockKind.FIGURE, order=1),
            Block("A paragraph after the chart, also long enough to stand alone as a chunk of text.", order=2),
        )
        page = Page(page_number=3, text="\n\n".join(b.text for b in blocks), blocks=blocks)
        return Document(document_id="d", source_name="d.pdf", pages=(page,))

    def test_a_figure_gets_its_own_chunk_on_its_own_page(self):
        chunks = build_chunker(ChunkingConfig(min_chunk_chars=500)).chunk(self.document())
        (figure,) = [c for c in chunks if c.metadata["kind"] == "figure"]
        assert figure.text == "Figure 1: Recall\nA bar chart."
        assert tuple(figure.pages) == (3,)
        assert len(chunks) == 3


@pytest.fixture(scope="module")
def parse():
    pytest.importorskip("docling")

    def run(pdf: bytes, captioner, max_figures: int = 8):
        config = IngestionConfig(parser="docling", max_figures=max_figures)
        return build_parser(config, captioner=captioner).parse_bytes(pdf, "figures.pdf")

    return run


def figures(document):
    return [(p.page_number, b.text) for p in document.pages for b in p.blocks if b.is_figure]


def prose(document):
    return " ".join(b.text for p in document.pages for b in p.blocks if not b.is_figure)


class TestDoclingFigures:
    def test_a_figure_is_cropped_described_and_joined_to_its_caption(self, parse):
        images = []
        document = parse(pdf_fixtures.figure_pdf(), lambda png: images.append(png) or DESCRIPTION)
        assert figures(document) == [(1, f"Figure 1: Recall by retrieval system\n{DESCRIPTION}")]
        assert [image[:8] for image in images] == [PNG_MAGIC]

    def test_the_caption_is_not_repeated_as_prose(self, parse):
        document = parse(pdf_fixtures.figure_pdf(), lambda png: DESCRIPTION)
        assert "Figure 1" not in prose(document)
        assert "retrieval component" in prose(document)

    def test_a_small_picture_is_skipped(self, parse):
        calls = []
        document = parse(pdf_fixtures.figure_pdf(size=40), lambda png: calls.append(png) or DESCRIPTION)
        assert calls == []
        assert figures(document) == []

    def test_at_most_max_figures_are_captioned(self, parse):
        calls = []
        document = parse(
            pdf_fixtures.figure_pdf(figures=3), lambda png: calls.append(png) or DESCRIPTION, max_figures=2
        )
        assert len(calls) == 2
        assert [page for page, _ in figures(document)] == [1, 2]

    def test_a_figure_the_model_cannot_describe_is_skipped_and_the_rest_is_kept(self, parse):
        def broken(png):
            raise GenerationError("The model service could not answer.")

        document = parse(pdf_fixtures.figure_pdf(), broken)
        assert figures(document) == []
        assert "retrieval component" in prose(document)

    def test_without_a_captioner_no_figure_is_read(self, parse):
        assert figures(parse(pdf_fixtures.figure_pdf(), None)) == []
