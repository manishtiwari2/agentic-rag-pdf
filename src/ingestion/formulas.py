"""Write fractions and roots on one line (DD-121).

A PDF stores a formula as loose characters plus thin lines: a fraction bar, and
the bar over a root. Reading the characters line by line loses both, and a model
then guesses the formula. This module uses the bars to write, for example,
``(QK^T)/(√(d_k))``.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right

UNREADABLE = "[formula not readable]"

#: Characters further than this from a bar are never part of its formula.
_REACH = 40.0
#: Largest gap between a bar and the text it belongs to, as a share of text size.
_BAR_GAP = 0.4


def linear_formulas(chars: list[dict], strokes: list[dict]) -> list[dict]:
    """The characters, with each fraction or root replaced by one inline item."""
    bars = {
        (round(s["x0"], 1), round(s["x1"], 1), round((s["top"] + s["bottom"]) / 2, 1))
        for s in strokes
        if s["bottom"] - s["top"] <= 1 and s["x1"] - s["x0"] > 2
    }
    # Rotated text depends on the file's own order, so that order is kept.
    order = {id(c): i for i, c in enumerate(chars)}
    chars = sorted(chars, key=_top)
    # An inner bar is shorter than the bar around it, so short bars go first.
    for x0, x1, y in sorted(bars, key=lambda bar: bar[1] - bar[0]):
        window = chars[
            bisect_left(chars, y - _REACH, key=_top) : bisect_right(
                chars, y + _REACH, key=_top
            )
        ]
        near = [c for c in window if c.get("upright", True) and c["text"].strip()]
        found = _root(near, x0, x1, y) or _fraction(near, x0, x1, y)
        if found:
            item, used = found
            gone = {id(c) for c in used}
            order[id(item)] = min(order[i] for i in gone)
            chars = sorted([c for c in chars if id(c) not in gone] + [item], key=_top)
    return sorted(chars, key=lambda c: order[id(c)])


def _top(char: dict) -> float:
    return char["top"]


def _middle(char: dict) -> float:
    return (char["top"] + char["bottom"]) / 2


def _root(
    near: list[dict], x0: float, x1: float, y: float
) -> tuple[dict, list[dict]] | None:
    sign = next(
        (
            c
            for c in near
            if c["text"] == "√"
            and abs(c["x1"] - x0) < 1.5
            and c["top"] - 2 <= y <= c["bottom"] + 2
        ),
        None,
    )
    if sign is None:
        return None
    inside = _side([c for c in near if c is not sign], x0, x1, y, below=True)
    text = _join("√({})", _text(inside))
    line = _largest(inside) if inside else sign
    return _item(text, [sign, *inside], line["top"], line), [sign, *inside]


def _fraction(
    near: list[dict], x0: float, x1: float, y: float
) -> tuple[dict, list[dict]] | None:
    above = _side(near, x0, x1, y, below=False)
    below = _side(near, x0, x1, y, below=True)
    if not above or not below:
        return None
    used = [*above, *below]
    ids = {id(c) for c in used}
    rest = [c for c in near if id(c) not in ids]
    # Text that runs on past the bar is a sentence with an underline.
    if any(_runs_on(rest, _largest(side), x0, x1) for side in (above, below)):
        return None
    # A fraction bar is as wide as its text. A table rule is wider, or has columns.
    size = _largest(above)["size"]
    if (
        min(c["x0"] for c in used) - x0 > 0.5 * size
        or x1 - max(c["x1"] for c in used) > 0.5 * size
    ):
        return None
    if any(_has_columns(side, size) for side in (above, below)):
        return None
    # A formula goes on close beside the bar. Without that, only a root proves
    # that this is not a table rule.
    beside = [
        c
        for c in rest
        if c["top"] < y < c["bottom"] and max(x0 - c["x1"], c["x0"] - x1) < 0.8 * size
    ]
    if not beside and not any("√" in c["text"] for c in used):
        return None
    line = min(beside, key=lambda c: max(x0 - c["x1"], c["x0"] - x1), default=None)
    text = _join("{}/{}", _group(_text(above)), _group(_text(below)))
    if line is None:
        return _item(text, used, y - size / 2, _largest(above)), used
    return _item(text, used, line["top"], line), used


def _side(
    near: list[dict], x0: float, x1: float, y: float, *, below: bool
) -> list[dict]:
    """Characters directly above or below a bar, with their raised and lowered parts."""
    column = [
        c
        for c in near
        if x0 - 0.5 <= (c["x0"] + c["x1"]) / 2 <= x1 + 0.5 and (_middle(c) > y) == below
    ]
    touching = [
        c
        for c in column
        if abs((c["top"] if below else c["bottom"]) - y) < _BAR_GAP * c["size"]
    ]
    if not touching:
        return []
    main = _largest(touching)
    return [c for c in column if main["top"] <= _middle(c) <= main["bottom"]]


def _largest(chars: list[dict]) -> dict:
    return max(chars, key=lambda c: c["size"])


def _runs_on(rest: list[dict], main: dict, x0: float, x1: float) -> bool:
    size = main["size"]
    return any(
        abs(c["bottom"] - main["bottom"]) < 0.15 * size
        and max(x0 - c["x1"], c["x0"] - x1) < 0.6 * size
        for c in rest
    )


def _has_columns(chars: list[dict], size: float) -> bool:
    ordered = sorted(chars, key=lambda c: c["x0"])
    return any(b["x0"] - a["x1"] > size for a, b in zip(ordered, ordered[1:]))


def _text(chars: list[dict]) -> str:
    """One line of text, with ``^`` and ``_`` for raised and lowered characters."""
    if not chars or any("(cid:" in c["text"] or UNREADABLE in c["text"] for c in chars):
        return UNREADABLE
    main = _largest(chars)
    parts: list[list[str]] = []
    previous = None
    for char in sorted(chars, key=lambda c: c["x0"]):
        shift = _middle(char) - _middle(main)
        small = char["size"] < 0.85 * main["size"] and abs(shift) > 0.1 * main["size"]
        mark = ("_" if shift > 0 else "^") if small else ""
        text = char["text"]
        if not mark and previous and char["x0"] - previous["x1"] > 0.2 * main["size"]:
            text = " " + text
        if parts and parts[-1][0] == mark:
            parts[-1][1] += text
        else:
            parts.append([mark, text])
        previous = char
    return "".join(mark + _group(text) if mark else text for mark, text in parts)


def _group(text: str) -> str:
    return text if len(text) == 1 or text == UNREADABLE else f"({text})"


def _join(template: str, *parts: str) -> str:
    return UNREADABLE if UNREADABLE in parts else template.format(*parts)


def _item(text: str, used: list[dict], top: float, line: dict) -> dict:
    """One character-like item that covers the formula and sits on ``line``."""
    moved = top - line["top"]
    return {
        **line,
        "text": text,
        "x0": min(c["x0"] for c in used),
        "x1": max(c["x1"] for c in used),
        "top": top,
        "bottom": line["bottom"] + moved,
        "doctop": line["doctop"] + moved,
    }
