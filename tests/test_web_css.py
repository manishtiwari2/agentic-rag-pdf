"""On a phone the source list opens above the Sources button (bug 40)."""

import re
from pathlib import Path

CSS = Path(__file__).resolve().parents[1] / "src/web/static/app.css"


def _phone_rule(css: str, selector: str) -> str:
    phone = css.split("@media (max-width: 760px)")[1]
    pattern = rf"^\s*{re.escape(selector)} \{{([^}}]*)\}}"
    found = re.search(pattern, phone, re.MULTILINE)
    return found[1] if found else ""


def _moves_the_list(css: str) -> bool:
    """A list placed apart from its button can land on top of it."""
    rule = _phone_rule(css, ".popover")
    return "position:" in rule or "bottom:" in rule


def test_phone_list_stays_above_its_button():
    css = CSS.read_text(encoding="utf-8")
    assert not _moves_the_list(css)
    assert "flex-basis: 100%" in _phone_rule(css, ".popover-wrap")


def test_a_list_pinned_to_the_screen_is_caught():
    pinned = ".popover { position: fixed; bottom: 5rem; }"
    assert _moves_the_list(f"@media (max-width: 760px) {{\n  {pinned}\n}}")
