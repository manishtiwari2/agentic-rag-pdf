"""Only English PDFs are accepted; others fail with `not_english` (DD-101)."""

from __future__ import annotations

import pytest

from src.config import IngestionConfig
from src.errors import NotEnglishError
from src.ingestion.language import english_stats

from . import pdf_fixtures as pdfs

ENGLISH = (
    "The government presented a new bill on Wednesday that is meant to strengthen the "
    "rights of workers. According to the ministry, the changes will take effect next year. "
    "The opposition criticised the draft as insufficient and called for more ambitious "
    "measures to improve the training of young people."
)
GERMAN = (
    "Die Bundesregierung hat am Mittwoch einen neuen Gesetzentwurf vorgelegt, der die Rechte "
    "der Arbeitnehmer stärken soll. Nach Angaben des Ministeriums werden die Änderungen im "
    "kommenden Jahr in Kraft treten. Die Opposition kritisierte den Entwurf als unzureichend "
    "und forderte weitergehende Maßnahmen, um die Bildung junger Menschen zu verbessern."
)
SPANISH = (
    "El gobierno presentó el miércoles un nuevo proyecto de ley para fortalecer los derechos "
    "de los trabajadores. Según el ministerio, los cambios entrarán en vigor el próximo año. "
    "La oposición criticó el texto por insuficiente y pidió medidas más ambiciosas para "
    "mejorar la formación de los jóvenes."
)
HINDI = "सरकार ने बुधवार को एक नया विधेयक पेश किया जिसका उद्देश्य कर्मचारियों के अधिकारों को मजबूत करना है। " * 5
CHINESE = "政府周三提出了一项新法案，旨在加强工人的权利。根据该部门的说法，这些变化将于明年生效。" * 5
MIN_RATE = IngestionConfig().min_english_rate


class TestEnglishStats:
    def test_english_scores_above_the_threshold(self):
        assert english_stats(ENGLISH)[1] > MIN_RATE * 2

    def test_english_without_spaces_still_scores_high(self):
        assert english_stats(ENGLISH.replace(" ", ""))[1] > MIN_RATE * 2

    @pytest.mark.parametrize("text", [GERMAN, SPANISH, HINDI, CHINESE])
    def test_other_languages_score_below_the_threshold(self, text):
        assert english_stats(text)[1] < MIN_RATE

    def test_empty_text_does_not_divide_by_zero(self):
        assert english_stats("") == (0, 0.0)


class TestParser:
    def test_a_german_pdf_is_rejected(self, make_parser):
        with pytest.raises(NotEnglishError, match="Only English"):
            make_parser().parse_bytes(pdfs.text_pdf(GERMAN, pages=3), "de.pdf")

    def test_an_english_pdf_is_accepted(self, make_parser):
        document = make_parser().parse_bytes(pdfs.text_pdf(ENGLISH, pages=3), "en.pdf")
        assert document.page_count == 3

    def test_a_very_short_document_is_too_small_to_judge(self, make_parser):
        assert make_parser().parse_bytes(pdfs.text_pdf(GERMAN[:150], pages=1), "short.pdf")

    def test_the_threshold_can_be_turned_off(self, make_parser):
        parser = make_parser(min_english_rate=0.0)
        assert parser.parse_bytes(pdfs.text_pdf(GERMAN, pages=3), "de.pdf")
