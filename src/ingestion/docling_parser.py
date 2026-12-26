"""Table extraction via Docling (DD-096).

Docling (MIT, TableFormer) reads borderless, merged-header and multi-page tables
better than pdfplumber. It has no font data, so text, headings and page
attribution stay with pdfplumber: this parser only swaps the table step.
OCR is off, as in the other backends.

With a captioner and ``max_figures`` it also finds figures (DD-104): each one is
cropped, described by the captioner and kept as a figure block with its caption.

If Docling is missing or fails on a file, the pdfplumber tables are used.
"""

from __future__ import annotations

import io
import logging
import re
from collections.abc import Callable
from functools import lru_cache

from ..config import IngestionConfig
from ..errors import GenerationError
from .ocr import OcrEngine
from .parser_base import render_table
from .pdfplumber_parser import PdfPlumberParser
from .render import crop_png

_Box = tuple[float, float, float, float]
_Table = tuple[str, _Box]
#: Caption text, the picture box (cropped for the captioner) and the block box
#: (picture plus caption).
_Figure = tuple[str, _Box, _Box]

_log = logging.getLogger(__name__)
_CAPTION_START = re.compile(r"(table|tab\.)\s*\d+", re.IGNORECASE)
_FIGURE_CAPTION_START = re.compile(r"(figure|fig\.)\s*\d+", re.IGNORECASE)
#: A picture shorter or narrower than this (points, one inch) is a logo or icon.
_MIN_FIGURE_PT = 72.0
#: Most space (in points) allowed between a table and its unlinked caption.
_CAPTION_MAX_GAP = 30.0


class DoclingParser(PdfPlumberParser):
    """pdfplumber text and layout, Docling tables."""

    name = "docling"

    def __init__(
        self,
        config: IngestionConfig | None = None,
        ocr_engine: OcrEngine | None = None,
        captioner: Callable[[bytes], str] | None = None,
    ) -> None:
        super().__init__(config, ocr_engine)
        self._captioner = captioner
        #: Tables by page number. None means Docling was not usable.
        self._tables: dict[int, list[_Table]] | None = None
        self._figures: dict[int, list[_Figure]] = {}

    def _extract(self, data: bytes, source_name: str):
        self._tables, self._figures = self._docling_layout(data, source_name) or (
            None,
            {},
        )
        return super()._extract(data, source_name)

    def _extract_figures(self, page) -> list[tuple[str, _Box]]:
        if self._captioner is None:
            return []
        found = []
        for caption, picture, block in self._figures.get(page.page_number, []):
            try:
                description = self._captioner(crop_png(page, picture)).strip()
            except (GenerationError, ValueError, OSError):
                # One figure that cannot be described must not fail the upload.
                _log.warning(
                    "Skipped a figure on page %s", page.page_number, exc_info=True
                )
                continue
            if description:
                found.append(("\n".join(filter(None, [caption, description])), block))
        return found

    def _extract_tables(self, page) -> list[_Table]:
        if self._tables is None:
            return super()._extract_tables(page)
        return self._tables.get(page.page_number, [])

    def _docling_layout(
        self, data: bytes, source_name: str
    ) -> tuple[dict[int, list[_Table]], dict[int, list[_Figure]]] | None:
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
            return tables, self._figure_boxes(document)
        except Exception:
            # An encrypted or corrupt file also lands here. pdfplumber then
            # raises the proper error for it.
            _log.warning(
                "Docling failed on %s; using pdfplumber tables",
                source_name,
                exc_info=True,
            )
            return None

    def _figure_boxes(self, document) -> dict[int, list[_Figure]]:
        """The first ``max_figures`` figures that are big enough, by page."""
        figures: dict[int, list[_Figure]] = {}
        if self._captioner is None:
            return figures
        found = 0
        for item in document.pictures:
            if found == self.config.max_figures:
                break
            read = _read_figure(item, document)
            if read:
                figures.setdefault(read[0], []).append(read[1])
                found += 1
        return figures


def prefetch_docling() -> None:
    """Load Docling's models, downloading them on first use."""
    from docling.datamodel.base_models import InputFormat  # noqa: PLC0415

    _converter().initialize_pipeline(InputFormat.PDF)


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
    boxes = [
        p.bbox.to_top_left_origin(height) for p in item.prov if p.page_no == page_number
    ]
    table_box = _union(boxes)
    captions = _captions(item, document, page_number, height, table_box, _CAPTION_START)
    if captions:
        # Cover the caption too, so pdfplumber does not also emit it as prose.
        boxes += [box for _, box in captions]
        rendered = " ".join(text for text, _ in captions) + "\n" + rendered
    return page_number, (rendered, _union(boxes))


def _read_figure(item, document) -> tuple[int, _Figure] | None:
    """One Docling picture as (page number, figure), or None if it is too small."""
    if not item.prov:
        return None
    page_number = item.prov[0].page_no
    height = document.pages[page_number].size.height
    boxes = [
        p.bbox.to_top_left_origin(height) for p in item.prov if p.page_no == page_number
    ]
    picture = _union(boxes)
    if min(picture[2] - picture[0], picture[3] - picture[1]) < _MIN_FIGURE_PT:
        return None
    captions = _captions(
        item, document, page_number, height, picture, _FIGURE_CAPTION_START
    )
    boxes += [box for _, box in captions]
    return page_number, (" ".join(text for text, _ in captions), picture, _union(boxes))


def _captions(
    item, document, page_number: int, height: float, box: _Box, start: re.Pattern
) -> list[tuple[str, object]]:
    """The item's caption as (text, top-left box). Docling often leaves a
    "Table 1: ..." line unlinked, so a line like that next to the item counts."""
    linked = [ref.resolve(document) for ref in item.captions]
    near = [
        text
        for text in document.texts
        if not linked
        and text.prov
        and text.prov[0].page_no == page_number
        and start.match(text.text)
        and _gap(text.prov[0].bbox.to_top_left_origin(height), box) <= _CAPTION_MAX_GAP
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
