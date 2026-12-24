from src.web.router import _readable


def test_table_marks_are_removed_for_display():
    passage = "| Code | Marks |\n| --- | --- |\n| DA |  |\nTotal 100"
    assert _readable(passage) == "Code · Marks\nDA\nTotal 100"


def test_text_that_is_not_a_table_row_is_kept():
    passage = (
        "GATE 2027 IIT Madras | Organizing Institute\n| open line\n--- not a table"
    )
    assert _readable(passage) == passage
