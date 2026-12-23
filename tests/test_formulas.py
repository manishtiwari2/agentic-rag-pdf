"""Fractions and roots are written on one line, or marked as not readable (DD-121)."""

from __future__ import annotations

from dataclasses import replace

import pymupdf
import pytest

from src.config import IngestionConfig, RAGConfig
from src.ingestion.formulas import UNREADABLE, linear_formulas
from src.ingestion.pdfplumber_parser import PdfPlumberParser


def _chars(text, x, top, size=10.0, width=5.0):
    return [
        {
            "text": t,
            "x0": x + i * width,
            "x1": x + (i + 1) * width,
            "top": top,
            "bottom": top + size,
            "doctop": top,
            "size": size,
            "upright": True,
            "fontname": "F",
        }
        for i, t in enumerate(text)
    ]


def _bar(x0, x1, y):
    return {"x0": x0, "x1": x1, "top": y, "bottom": y}


def _read(chars, bars):
    items = [c for c in linear_formulas(chars, bars) if c["text"].strip()]
    return "".join(c["text"] for c in sorted(items, key=lambda c: c["x0"]))


def _attention(denominator="d"):
    """REAL04: the positions are those of "Attention Is All You Need", page 4."""
    chars = [
        *_chars("softmax(", 315.6, 406.7),
        *_chars("QK", 355.6, 400.0, width=8.5),
        *_chars("T", 372.7, 398.8, size=7),
        *_chars("√", 358.1, 406.4, width=8.3),
        *_chars(denominator, 366.4, 414.2),
        *_chars("k", 371.6, 418.1, size=7, width=4.5),
        *_chars(")V", 380.1, 406.7),
    ]
    return chars, [_bar(355.6, 378.9, 412.3), _bar(366.4, 376.5, 414.3)]


def test_the_attention_formula_keeps_its_fraction_and_root():
    assert _read(*_attention()) == "softmax((QK^T)/(√(d_k)))V"


def test_a_formula_with_an_unknown_glyph_is_marked_and_never_guessed():
    assert _read(*_attention(denominator=["(cid:80)"])) == f"softmax({UNREADABLE})V"


def test_a_root_inside_a_sentence_stays_on_its_line():
    chars = [
        *_chars("by", 237.5, 320.4),
        *_chars("√", 250.0, 312.5, width=8.3),
        *_chars("d", 258.4, 320.2),
        *_chars("k", 263.5, 324.1, size=7),
        *_chars(",and", 268.6, 320.4),
        *_chars("nextline", 240.0, 331.3),
    ]
    out = linear_formulas(chars, [_bar(258.4, 268.4, 320.3)])
    root = next(c for c in out if "√" in c["text"])
    assert (root["text"], root["top"]) == ("√(d_k)", 320.2)
    assert len(out) == len(chars) - 2


@pytest.mark.parametrize(
    ("chars", "bar"),
    [
        pytest.param(
            [
                *_chars("see", 80, 100),
                *_chars("this", 100, 100),
                *_chars("one", 123, 100),
                *_chars("next line of text", 80, 112),
            ],
            _bar(100, 120, 111),
            id="underline",
        ),
        pytest.param(
            [*_chars("Recall", 100, 100), *_chars("0.89", 100, 112)],
            _bar(100, 130, 111),
            id="table-rule",
        ),
        pytest.param(
            [
                *_chars("ab", 100, 100),
                *_chars("cd", 130, 100),
                *_chars("ef", 100, 112),
                *_chars("gh", 130, 112),
                *_chars("x", 93, 106),
            ],
            _bar(100, 140, 111),
            id="table-columns",
        ),
        pytest.param(
            _chars("√2 is a number", 100, 100),
            _bar(300, 400, 105),
            id="root-without-bar",
        ),
    ],
)
def test_other_lines_change_nothing(chars, bar):
    assert linear_formulas(chars, [bar]) == chars


def _fraction_pdf():
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(
        pymupdf.Rect(72, 300, 520, 500),
        "The speed is the distance over the time. " * 8,
        fontsize=11,
    )
    page.insert_text((100, 200), "v =", fontsize=11)
    page.insert_text((121, 193), "ab", fontsize=11)
    page.insert_text((121, 208), "cd", fontsize=11)
    page.draw_line((120, 197), (134, 197), width=0.4)
    return doc.tobytes()


def test_the_parser_uses_it_and_the_setting_turns_it_off():
    on = PdfPlumberParser().parse_bytes(_fraction_pdf(), "f.pdf").pages[0].text
    off_config = IngestionConfig(linear_formulas=False)
    off = (
        PdfPlumberParser(off_config).parse_bytes(_fraction_pdf(), "f.pdf").pages[0].text
    )
    assert "v = (ab)/(cd)" in on
    assert "(ab)/(cd)" not in off

    config = RAGConfig.offline()
    old = replace(config, ingestion=replace(config.ingestion, linear_formulas=False))
    assert old.fingerprint() != config.fingerprint()
