"""Sideways and upside-down text is read in order (DD-128)."""

import pymupdf
import pytest

from src.ingestion.highlight import render_highlight
from src.ingestion.pdfplumber_parser import PdfPlumberParser

SENTENCE = "The emergency contact is Elena Diaz."
BODY = " The team reviewed the figures and recorded the results in the monthly report."


def _pdf(rotation: int, hidden: str = "", stamp: str = "") -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(62, 100, 520, 500), SENTENCE + BODY, fontsize=12)
    if hidden:
        page.insert_text((72, 600), hidden, color=(1, 1, 1))
    if stamp:
        page.insert_text((30, 600), stamp, rotate=90)
    page.set_rotation(rotation)
    data = doc.tobytes()
    doc.close()
    return data


def _text(data: bytes) -> str:
    document = PdfPlumberParser().parse_bytes(data, "rotated.pdf")
    return " ".join(" ".join(page.text.split()) for page in document.pages)


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_a_turned_page_is_read_in_order_and_highlighted(rotation):
    data = _pdf(rotation)
    assert SENTENCE + BODY in _text(data)
    assert render_highlight(data, 1, SENTENCE)[1]


def test_hidden_text_on_a_sideways_page_is_still_dropped():
    text = _text(_pdf(90, hidden="CANARYSIDEWAYS"))
    assert SENTENCE in text and "CANARYSIDEWAYS" not in text


def test_a_sideways_margin_stamp_does_not_turn_the_page():
    assert SENTENCE + BODY in _text(_pdf(0, stamp="arXiv:2401.00001"))
