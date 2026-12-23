"""Select and calculate with cells from the prompt's table evidence."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext

from ..agents.text import content_terms, stems
from .evidence import EvidenceItem

_OPERATIONS = {
    "sum": r"\b(?:sum of|combined total|add together)\b",
    "difference": r"\b(?:(?:absolute|numeric(?:al)?) difference|(?:calculate|compute) (?:the )?difference)\b",
    "subtract": r"\b(?:minus|subtract|how (?:much|many) more)\b",
    "multiply": r"\b(?:multiply|multiplied by|product of)\b",
    "divide": r"\b(?:divide|divided by|ratio of)\b",
    "average": r"\b(?:average of|mean of)\b",
    "percent_change": r"\b(?:percent(?:age)? change)\b",
}
_CELL = re.compile(
    r"([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|[+-]?\.\d+)\s*(%|[A-Za-z][A-Za-z0-9]*)?"
)
_HEADER_UNIT = re.compile(r"\((%|[A-Za-z][A-Za-z0-9]*)\)\s*$")
_MAXIMUM = re.compile(r"\b(?:highest|largest|greatest|maximum)\b", re.IGNORECASE)
_MINIMUM = re.compile(r"\b(?:lowest|smallest|minimum)\b", re.IGNORECASE)
_COMPARISON = re.compile(
    r"\bhow much (?:(higher|greater|larger)|lower|smaller)\b.*\bthan\b", re.IGNORECASE
)
_OPERATION_WORDS = stems(
    "highest largest greatest maximum lowest smallest minimum "
    "much higher greater larger lower smaller than value table"
)
_SUMMARY_ROW = re.compile(
    r"\b(?:total|subtotal|sum|average|mean|median|overall|all)\b", re.IGNORECASE
)


def operation_for(question: str) -> str | None:
    matches = [
        op
        for op, pattern in _OPERATIONS.items()
        if re.search(pattern, question, re.IGNORECASE)
    ]
    if not matches:
        return None
    return matches[0] if len(matches) == 1 else "ambiguous"


def _pipe_row(line: str) -> tuple[str, ...]:
    line = line.strip()
    if not (line.startswith("|") and line.endswith("|")):
        return ()
    return tuple(cell.strip() for cell in line[1:-1].split("|"))


@dataclass(frozen=True)
class Table:
    marker: int
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]

    def to_record(self) -> dict[str, object]:
        return {"evidence": self.marker, "columns": self.columns, "rows": self.rows}


def prompt_tables(evidence: list[EvidenceItem]) -> list[Table]:
    tables = []
    for item in evidence:
        if item.chunk.metadata.get("kind") != "table":
            continue
        lines = [_pipe_row(line) for line in item.text.splitlines()]
        for index, rule in enumerate(lines[1:], start=1):
            header = lines[index - 1]
            if (
                not rule
                or len(rule) != len(header)
                or any(cell != "---" for cell in rule)
            ):
                continue
            rows = []
            for row in lines[index + 1 :]:
                if len(row) != len(header):
                    break
                rows.append(row)
            if rows:
                tables.append(Table(item.number, header, tuple(rows)))
            break
    return tables


@dataclass(frozen=True)
class TableCalculation:
    operation: str
    cells: tuple[tuple[int, int, int], ...]
    values: tuple[str, ...]
    result: str

    def answer(self) -> str:
        markers = ", ".join(
            f"C{number}" for number in dict.fromkeys(cell[0] for cell in self.cells)
        )
        return f"{self.result} [{markers}]"

    def to_record(self) -> dict[str, object]:
        return {
            "operation": self.operation,
            "cells": self.cells,
            "values": self.values,
            "result": self.result,
        }


def _position(label: str, question: str) -> int | None:
    match = (
        re.search(rf"(?<!\w){re.escape(label)}(?!\w)", question, re.IGNORECASE)
        if label
        else None
    )
    return match.start() if match else None


def _named_columns(table: Table, question: str) -> list[int]:
    return [
        i
        for i, label in enumerate(table.columns)
        if _position(_HEADER_UNIT.sub("", label).strip(), question) is not None
    ]


def compare_named(
    question: str, evidence: list[EvidenceItem]
) -> TableCalculation | None:
    """Compare cells the question names, or None when code is not sure (DD-120).

    None sends the question to the model, so every doubt ends here: no single
    matching table, a cut-off table, or a word the table does not explain.
    """
    largest, smallest = _MAXIMUM.search(question), _MINIMUM.search(question)
    comparison = _COMPARISON.search(question)
    if sum(map(bool, (largest, smallest, comparison))) != 1:
        return None
    named = [
        (table, columns)
        for table in prompt_tables(evidence)
        # The first column holds the row names.
        if (columns := [i for i in _named_columns(table, question) if i])
    ]
    if len(named) != 1 or len(named[0][1]) != 1:
        return None
    table, (column,) = named[0]
    if any(e.truncated for e in evidence if e.number == table.marker):
        return None
    rows = sorted(
        (position, number)
        for number, row in enumerate(table.rows, start=1)
        if (position := _position(row[0], question)) is not None
    )
    words = [*table.columns, *(table.rows[number - 1][0] for _, number in rows)]
    if (
        stems(" ".join(content_terms(question)))
        - stems(" ".join(words))
        - _OPERATION_WORDS
    ):
        return None

    numbers = [number for _, number in rows]
    if comparison:
        if len(numbers) != 2:
            return None
        if not comparison[1]:
            numbers.reverse()
        cells = [[table.marker, number, column + 1] for number in numbers]
        return calculate("subtract", json.dumps({"cells": cells}), [table])
    if len(numbers) == 1:
        return None
    return _extreme(table, column, numbers, "maximum" if largest else "minimum")


def _extreme(
    table: Table, column: int, numbers: list[int], operation: str
) -> TableCalculation | None:
    numbers = numbers or list(range(1, len(table.rows) + 1))
    labels = [table.rows[number - 1][0] for number in numbers]
    values = [table.rows[number - 1][column] for number in numbers]
    parsed = [cell for value in values if (cell := _number(value))]
    header_unit = _HEADER_UNIT.search(table.columns[column])
    units = {unit or (header_unit[1] if header_unit else "") for _, unit in parsed}
    if (
        len(parsed) != len(values)
        or len(values) < 2
        or len(units) != 1
        or any(not label or _SUMMARY_ROW.search(label) for label in labels)
    ):
        return None
    amounts = [amount for amount, _ in parsed]
    best = max(amounts) if operation == "maximum" else min(amounts)
    winners = [i for i, amount in enumerate(amounts) if amount == best]
    value = values[winners[0]]
    if header_unit and not parsed[winners[0]][1]:
        value += header_unit[1] if header_unit[1] == "%" else f" {header_unit[1]}"
    return TableCalculation(
        operation,
        tuple((table.marker, number, column + 1) for number in numbers),
        tuple(values),
        f"{', '.join(labels[i] for i in winners)}: {value}",
    )


def _number(cell: str) -> tuple[Decimal, str] | None:
    match = _CELL.fullmatch(cell)
    if not match or len(match[1]) > 24:
        return None
    return Decimal(match[1].replace(",", "")), match[2] or ""


def calculate(operation: str, raw: str, tables: list[Table]) -> TableCalculation | None:
    try:
        plan = json.loads(raw) if len(raw) <= 4096 else None
    except (ValueError, RecursionError):
        return None
    if (
        not isinstance(plan, dict)
        or set(plan) != {"cells"}
        or not isinstance(plan["cells"], list)
    ):
        return None
    cells = plan["cells"]
    if not 2 <= len(cells) <= 8:
        return None
    if (
        operation in {"difference", "subtract", "divide", "percent_change"}
        and len(cells) != 2
    ):
        return None

    if len(tables) == 1:
        # Small models leave out the evidence number when there is one table (DD-118).
        cells = [
            [tables[0].marker, *cell]
            if isinstance(cell, list) and len(cell) == 2
            else cell
            for cell in cells
        ]

    by_marker = {table.marker: table for table in tables}
    references, values, numbers, units = [], [], [], []
    for cell in cells:
        if (
            not isinstance(cell, list)
            or len(cell) != 3
            or any(type(part) is not int or part < 1 for part in cell)
        ):
            return None
        marker, row, column = cell
        table = by_marker.get(marker)
        if table is None or row > len(table.rows) or column > len(table.columns):
            return None
        coordinate = (marker, row, column)
        value = table.rows[row - 1][column - 1]
        parsed = _number(value)
        if coordinate in references or parsed is None:
            return None
        references.append(coordinate)
        values.append(value)
        number, unit = parsed
        header_unit = _HEADER_UNIT.search(table.columns[column - 1])
        if header_unit and unit and unit != header_unit[1]:
            return None
        numbers.append(number)
        units.append(unit or (header_unit[1] if header_unit else ""))

    if len(set(units)) != 1 or operation == "multiply" and units[0]:
        return None
    with localcontext(Context(prec=28, rounding=ROUND_HALF_EVEN)):
        result = _arithmetic(operation, numbers, units[0])
    return (
        TableCalculation(operation, tuple(references), tuple(values), result)
        if result is not None
        else None
    )


def _arithmetic(operation: str, numbers: list[Decimal], unit: str) -> str | None:
    first, second = numbers[:2]
    if operation == "sum":
        result = sum(numbers, Decimal(0))
    elif operation in {"difference", "subtract"}:
        result = abs(first - second) if operation == "difference" else first - second
        if unit == "%":
            unit = "percentage points"
    elif operation == "multiply":
        result = Decimal(1)
        for number in numbers:
            result *= number
    elif operation == "average":
        result = sum(numbers, Decimal(0)) / len(numbers)
    elif operation == "divide" and second:
        result, unit = first / second, ""
    elif operation == "percent_change" and first > 0:
        result, unit = (second - first) / first * 100, "%"
    else:
        return None
    value = format(result.normalize() if result else Decimal(0), "f")
    separator = " " if unit and unit != "%" else ""
    return f"{value}{separator}{unit}"


def scripted_cell_selection(prompt: str) -> str:
    """The offline stand-in can select rows and a column named in the question."""
    data = json.loads(prompt)
    question = data["question"]

    selected = []
    for table in data["tables"]:
        columns = _named_columns(
            Table(table["evidence"], table["columns"], ()), question
        )
        if len(columns) != 1:
            continue
        column = columns[0]
        for row_number, row in enumerate(table["rows"], start=1):
            matched = _position(row[0], question)
            if matched is not None and _number(row[column]) is not None:
                selected.append((matched, [table["evidence"], row_number, column + 1]))
    if len({matched for matched, _ in selected}) != len(selected):
        return json.dumps({"cells": []})
    subtract_from = data["operation"] == "subtract" and bool(
        re.search(r"\bsubtract\b.*\bfrom\b", question, re.IGNORECASE)
    )
    return json.dumps(
        {"cells": [cell for _, cell in sorted(selected, reverse=subtract_from)]}
    )
