"""Table extraction via Docling (DD-096).

Docling (MIT, TableFormer) reads borderless, merged-header and multi-page tables
better than pdfplumber. It has no font data, so text, headings and page
attribution stay with pdfplumber: this parser only swaps the table step.
OCR is off, as in the other backends.

If Docling is missing or fails on a file, the pdfplumber tables are used.
"""

from __future__ import annotations

import io
import logging
import re
from functools import lru_cache

from ..config import IngestionConfig
from .ocr import OcrEngine
from .parser_base import render_table
from .pdfplumber_parser import PdfPlumberParser

_Box = tuple[float, float, float, float]
_Table = tuple[str, _Box]

_log = logging.getLogger(__name__)
_CAPTION_START = re.compile(r"(table|tab\.)\s*\d+", re.IGNORECASE)
#: Most space (in points) allowed between a table and its unlinked caption.
_CAPTION_MAX_GAP = 30.0


class DoclingParser(PdfPlumberParser):
    """pdfplumber text and layout, Docling tables."""

    name = "docling"

    def __init__(
        self, config: IngestionConfig | None = None, ocr_engine: OcrEngine | None = None
    ) -> None:
        super().__init__(config, ocr_engine)
        #: Tables by page number. None means Docling was not usable.
        self._tables: dict[int, list[_Table]] | None = None

    def _extract(self, data: bytes, source_name: str):
        self._tables = self._docling_tables(data, source_name)
        return super()._extract(data, source_name)

    def _extract_tables(self, page) -> list[_Table]:
        if self._tables is None:
            return super()._extract_tables(page)
        return self._tables.get(page.page_number, [])

    def _docling_tables(self, data: bytes, source_name: str) -> dict[int, list[_Table]] | None:
        try:
            from docling.datamodel.base_models import DocumentStream  # noqa: PLC0415

            result = _converter().convert(
                DocumentStream(name=source_name, stream=io.BytesIO(data)),
                max_num_pages=self.config.max_pages + 1,
            )
            document = result.document
            tables: dict[int, list[_Table]] = {}
            for item in document.tables:
                found = _read_table(item, document)
                if found:
                    page_number, table = found
                    tables.setdefault(page_number, []).append(table)
            return tables
        except Exception:
            # An encrypted or corrupt file also lands here. pdfplumber then
            # raises the proper error for it.
            _log.warning("Docling failed on %s; using pdfplumber tables", source_name, exc_info=True)
            return None


@lru_cache(maxsize=1)
def _converter():
    """One converter per process: loading the table model is the slow part."""
    from docling.datamodel.base_models import InputFormat  # noqa: PLC0415
    from docling.datamodel.pipeline_options import PdfPipelineOptions  # noqa: PLC0415
    from docling.document_converter import DocumentConverter, PdfFormatOption  # noqa: PLC0415

    options = PdfPipelineOptions(do_ocr=False, do_table_structure=True)
    return DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
    )


def _read_table(item, document) -> tuple[int, _Table] | None:
    """One Docling table as (page number, (Markdown, top-left bbox))."""
    if not item.prov:
        return None
    rendered = render_table([[cell.text for cell in row] for row in item.data.grid])
    if not rendered:
        return None

    page_number = item.prov[0].page_no
    height = document.pages[page_number].size.height
    boxes = [p.bbox.to_top_left_origin(height) for p in item.prov if p.page_no == page_number]
    table_box = _union(boxes)
    captions = _captions(item, document, page_number, height, table_box)
    if captions:
        # Cover the caption too, so pdfplumber does not also emit it as prose.
        boxes += [box for _, box in captions]
        rendered = " ".join(text for text, _ in captions) + "\n" + rendered
    return page_number, (rendered, _union(boxes))


def _captions(item, document, page_number: int, height: float, table_box) -> list[tuple[str, object]]:
    """The table's caption as (text, top-left box). Docling often leaves a
    "Table 1: ..." line unlinked, so a line like that next to the table counts."""
    linked = [ref.resolve(document) for ref in item.captions]
    near = [
        text
        for text in document.texts
        if not linked
        and text.prov
        and text.prov[0].page_no == page_number
        and _CAPTION_START.match(text.text)
        and _gap(text.prov[0].bbox.to_top_left_origin(height), table_box) <= _CAPTION_MAX_GAP
    ]
    return [
        (text.text, text.prov[0].bbox.to_top_left_origin(height))
        for text in linked or near
        if text.prov
    ]


def _union(boxes) -> _Box:
    return (
        min(b.l for b in boxes),
        min(b.t for b in boxes),
        max(b.r for b in boxes),
        max(b.b for b in boxes),
    )


def _gap(box, table_box: _Box) -> float:
    """Vertical distance between a box and the table (0 when they overlap)."""
    return max(box.t - table_box[3], table_box[1] - box.b, 0.0)
