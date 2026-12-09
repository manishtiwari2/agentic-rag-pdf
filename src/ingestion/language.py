"""English check without a language-detection package (DD-101).

It counts common English letter groups per letter. Unlike a word list, it still
works when a PDF's text comes out with the spaces missing.
"""

from __future__ import annotations

import re

_LETTER = re.compile(r"[^\W\d_]")
_ENGLISH_GROUPS = ("the", "ing", "and")


def english_stats(text: str) -> tuple[int, float]:
    """Return the number of letters and the English letter groups found per letter."""
    folded = text.casefold()
    letters = len(_LETTER.findall(folded))
    return letters, sum(folded.count(group) for group in _ENGLISH_GROUPS) / max(letters, 1)
