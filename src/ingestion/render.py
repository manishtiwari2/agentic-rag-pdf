"""Rendering a single page for human verification (EXPERIMENT_PLAN.md section 2).

Verifying an `evidence_pages` entry means opening the PDF and looking, for
every question. This turns one 1-based page into a PNG so
`src/benchmark/inspect.py` can hand a reviewer something to look at from the
terminal, without a second PDF library: pdfplumber (DD-033's default parser)
already pulls in pypdfium2 and Pillow, and can rasterize a page through them.

Kept in `src/ingestion/` rather than `src/benchmark/` because
`tests/test_architecture.py` confines every `import pdfplumber` to this
layer -- rendering is PDF-library work like parsing is, even though it is
used only by the benchmark tooling.
"""

from __future__ import annotations

import io
import math
import os
from collections.abc import Iterator

from ..errors import PDFReadError


def render_page_images(
    data: bytes,
    page_numbers: list[int],
    *,
    resolution: int = 300,
    max_pixels: int,
) -> Iterator[tuple[int, object]]:
    """Render 1-based pages of an in-memory PDF to Pillow images, for OCR (DD-067).

    Opens the file once for all pages. Uses the same pdfplumber -> pypdfium2
    path as ``render_page_png``, so OCR adds no PDF library.
    """
    try:
        import pdfplumber
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise PDFReadError(
            "pdfplumber is required to render a page for OCR but is not "
            "installed. Install it with `pip install pdfplumber`."
        ) from exc

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for number in page_numbers:
            page = pdf.pages[number - 1]
            width = math.ceil(page.width * resolution / 72)
            height = math.ceil(page.height * resolution / 72)
            if width * height > max_pixels:
                raise PDFReadError(f"Page {number} exceeds the OCR image size limit.")
            try:
                image = page.to_image(resolution=resolution).original
            except Exception as exc:
                raise PDFReadError(f"Page {number} could not be rendered for OCR.") from exc
            with image:
                yield number, image


def render_page_png(
    path: str | os.PathLike[str],
    page_number: int,
    *,
    resolution: int = 150,
    password: str | None = None,
) -> bytes:
    """Render 1-based `page_number` of the PDF at `path` to PNG bytes."""
    try:
        import pdfplumber
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise PDFReadError(
            "pdfplumber is required to render a page but is not installed. "
            "Install it with `pip install pdfplumber`."
        ) from exc

    source_name = os.path.basename(os.fspath(path))
    try:
        pdf = pdfplumber.open(os.fspath(path), password=password or "")
    except Exception as exc:
        raise PDFReadError(f"{source_name} could not be opened: {exc}.") from exc

    try:
        page_count = len(pdf.pages)
        if page_number < 1 or page_number > page_count:
            raise PDFReadError(
                f"Page {page_number} is out of range for {source_name} "
                f"(pages 1..{page_count})."
            )
        image = pdf.pages[page_number - 1].to_image(resolution=resolution)
        buffer = io.BytesIO()
        image.original.save(buffer, format="PNG")
        return buffer.getvalue()
    finally:
        pdf.close()


def crop_png(page, bbox: tuple[float, float, float, float], *, resolution: int = 150) -> bytes:
    """Crop a top-left box of an open pdfplumber page to PNG bytes (DD-104).

    The box is clipped to the page, because layout models can land a little outside it.
    """
    x0, top, x1, bottom = bbox
    box = (max(x0, 0), max(top, 0), min(x1, page.width), min(bottom, page.height))
    buffer = io.BytesIO()
    page.crop(box).to_image(resolution=resolution).original.save(buffer, format="PNG")
    return buffer.getvalue()
