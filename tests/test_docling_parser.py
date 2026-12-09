"""The Docling table backend (DD-096): cell-level checks on four table layouts."""

from __future__ import annotations

import pytest

from src.config import IngestionConfig
from src.ingestion import docling_parser
from src.ingestion.parser import build_parser

from . import pdf_fixtures

pytest.importorskip("docling")


@pytest.fixture(scope="module")
def docling():
    return build_parser(IngestionConfig(parser="docling"))


def tables(document):
    return [(p.page_number, b.text) for p in document.pages for b in p.blocks if b.is_table]


def prose(document):
    return " ".join(b.text for p in document.pages for b in p.blocks if not b.is_table)


class TestDoclingTables:
    def test_a_ruled_table_keeps_every_cell_in_its_row(self, docling):
        document = docling.parse_bytes(pdf_fixtures.table_pdf(), "ruled.pdf")
        assert [text for _, text in tables(document)] == [
            "| System | Recall | Latency |\n| --- | --- | --- |\n"
            "| Dense | 0.71 | 4.2 s |\n| Hybrid | 0.83 | 5.1 s |\n| Rerank | 0.89 | 6.8 s |"
        ]

    def test_a_borderless_table_is_found(self, docling):
        document = docling.parse_bytes(pdf_fixtures.table_pdf(ruled=False), "borderless.pdf")
        (_, text), = tables(document)
        assert "| Hybrid | 0.83 | 5.1 s |" in text

    def test_a_merged_header_stays_above_its_columns(self, docling):
        document = docling.parse_bytes(pdf_fixtures.table_pdf(merge_header=True), "merged.pdf")
        (_, text), = tables(document)
        assert text.splitlines()[0] == "| System | Retrieval | Retrieval |"
        assert "| Rerank | 0.89 | 6.8 s |" in text

    def test_a_table_over_two_pages_keeps_each_row_on_its_own_page(self, docling):
        document = docling.parse_bytes(pdf_fixtures.multipage_table_pdf(), "multipage.pdf")
        found = dict(tables(document))
        assert "| Hybrid | 0.83 | 5.1 s |" in found[1]
        assert "| Fusion | 0.91 | 7.4 s |" in found[2]
        assert "Fusion" not in found[1]

    def test_the_caption_joins_the_table_and_is_not_repeated_as_prose(self, docling):
        caption = "Table 1: Recall and latency by system"
        document = docling.parse_bytes(pdf_fixtures.table_pdf(caption=caption), "caption.pdf")
        (_, text), = tables(document)
        assert text.startswith(caption + "\n| System |")
        assert caption not in prose(document)

    def test_a_table_is_not_also_emitted_as_prose(self, docling):
        document = docling.parse_bytes(pdf_fixtures.table_pdf(), "ruled.pdf")
        assert "0.83" not in prose(document)


class TestFallback:
    def test_pdfplumber_tables_are_used_when_docling_fails(self, monkeypatch):
        def broken():
            raise RuntimeError("no model")

        monkeypatch.setattr(docling_parser, "_converter", broken)
        parser = build_parser(IngestionConfig(parser="docling"))
        document = parser.parse_bytes(pdf_fixtures.structured_pdf(), "structured.pdf")
        assert any("Hybrid" in text for _, text in tables(document))

    def test_an_encrypted_file_still_raises_the_encrypted_error(self, docling):
        from src.errors import EncryptedPDFError

        with pytest.raises(EncryptedPDFError):
            docling.parse_bytes(pdf_fixtures.encrypted_pdf(), "locked.pdf")
