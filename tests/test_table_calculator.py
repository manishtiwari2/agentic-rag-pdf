"""Arithmetic uses only numeric cells available in the answer prompt."""

from dataclasses import replace
import json

import pytest

from src.chunking.base import Chunk
from src.config import GenerationConfig, RAGConfig
from src.generation.generator import GroundedGenerator
from src.generation.prompts import ABSTENTION_SENTENCE, DOCUMENT_TEXT_IS_DATA
from src.generation.table_calculator import Table, calculate
from src.pipeline import build_pipeline
from src.retrieval.retriever import RetrievedChunk


def table_chunk(text, page, *, kind="table"):
    chunk = Chunk(f"table-{page}", "doc", text, (page,), metadata={"kind": kind})
    return RetrievedChunk(chunk, score=1.0, rank=page)


class Selector:
    name = "test/selector"

    def __init__(self, response):
        self.response = response
        self.prompt = None

    def generate(self, system_prompt, user_prompt):
        assert DOCUMENT_TEXT_IS_DATA in system_prompt
        self.prompt = json.loads(user_prompt)
        return self.response


@pytest.mark.parametrize(
    ("operation", "values", "result"),
    [
        ("sum", ("1,200", "2.5"), "1202.5"),
        ("difference", ("0.71", "0.83"), "0.12"),
        ("subtract", ("40%", "65%"), "-25 percentage points"),
        ("average", ("4 s", "6 s"), "5 s"),
        ("multiply", ("-2", ".3"), "-0.6"),
        ("divide", ("8 s", "4 s"), "2"),
        ("percent_change", ("40", "50"), "25%"),
    ],
)
def test_decimal_operations(operation, values, result):
    table = Table(1, ("Value",), ((values[0],), (values[1],)))
    calculation = calculate(operation, '{"cells":[[1,1,1],[1,2,1]]}', [table])
    assert calculation is not None and calculation.result == result


@pytest.mark.parametrize(
    ("response", "question"),
    [
        ('{"cells":[[1,1,2],[2,1,2]]}', "What is the combined total?"),
        ('{"cells":[[1,1,2],[1,3,2]]}', "What is the combined total?"),
        ('{"cells":[[1,1,2],[1,1,2]]}', "What is the combined total?"),
        ('{"cells":[[1,1,2],[1,2,1]]}', "What is the combined total?"),
        ('{"cells":[[1,1,2],[1,true,2]]}', "What is the combined total?"),
        ('{"cells":[[1,1,2],[1,2,2]],"result":12}', "What is the combined total?"),
        ('{"cells":[[1,1,2],[1,2,2]]}', "What is the ratio of the two rows?"),
        ("The total is 12. [C1]", "What is the combined total?"),
    ],
)
def test_unsafe_plans_refuse(response, question):
    table = table_chunk(
        "| Label | Value |\n| --- | --- |\n| North | 12 |\n| South | 0 |", 4
    )
    result = GroundedGenerator(
        backend=Selector(response), table_calculator=True
    ).generate(question, [table])
    assert result.answer == ABSTENTION_SENTENCE
    assert result.abstention_reason == "invalid_table_operands"
    assert result.citations == ()


def test_a_missing_evidence_number_is_filled_in_for_one_table():
    table = Table(3, ("System", "Recall"), (("Dense", "0.71"), ("Hybrid", "0.83")))
    raw = '{"cells":[[2,2],[1,2]]}'
    calculation = calculate("subtract", raw, [table])
    assert calculation is not None and calculation.answer() == "0.12 [C3]"
    # With two tables the code cannot know which one the model meant.
    assert calculate("subtract", raw, [table, replace(table, marker=4)]) is None
    assert calculate("subtract", '{"cells":[[2],[1]]}', [table]) is None


def test_grounded_calculation_cites_each_source_page():
    north = table_chunk("| Label | Time (s) |\n| --- | --- |\n| North | 12 |", 44)
    south = table_chunk("| Label | Time (s) |\n| --- | --- |\n| South | 4 |", 57)
    backend = Selector('{"cells":[[1,1,2],[2,1,2]]}')
    result = GroundedGenerator(backend=backend, table_calculator=True).generate(
        "What is the sum of North and South Time?",
        [north, south],
    )
    assert result.answer == "16 s [C1, C2]"
    assert result.cited_pages == (44, 57)
    assert result.metadata["table_calculation"]["values"] == ("12", "4")
    assert backend.prompt == {
        "question": "What is the sum of North and South Time?",
        "operation": "sum",
        "tables": [
            {
                "evidence": 1,
                "columns": ["Label", "Time (s)"],
                "rows": [["North", "12"]],
            },
            {"evidence": 2, "columns": ["Label", "Time (s)"], "rows": [["South", "4"]]},
        ],
    }


def test_truncated_rows_and_prose_are_unavailable():
    prefix = "| Label | Time |\n| --- | --- |\n| North | 12 s |"
    table = table_chunk(prefix + "\n| South | 4 s |", 4)
    prose = table_chunk(prefix, 9, kind="text")
    backend = Selector('{"cells":[[1,1,2],[1,2,2]]}')
    generator = GroundedGenerator(
        GenerationConfig(max_evidence_chars=len(prefix) + 10),
        backend,
        table_calculator=True,
    )
    question = "What is the combined total?"
    assert generator.generate(question, [prose]).model_calls == 0
    assert backend.prompt is None
    result = generator.generate(question, [table])
    assert result.abstained and result.model_calls == 1
    assert backend.prompt["tables"][0]["rows"] == [["North", "12 s"]]


def test_mismatched_units_refuse():
    table = Table(1, ("Value",), (("1 s",), ("2 ms",)))
    assert calculate("sum", '{"cells":[[1,1,1],[1,2,1]]}', [table]) is None


def test_offline_selector_uses_named_column_and_subtraction_order():
    table = table_chunk(
        "| Label | Time (s) |\n| --- | --- |\n| North | 12 |\n| South | 4 |", 4
    )
    generator = GroundedGenerator(
        GenerationConfig(backend="scripted"), table_calculator=True
    )
    result = generator.generate("Subtract South Time from North Time.", [table])
    assert result.answer == "8 s [C1]"


@pytest.mark.parametrize("strategy", ["agentic", "adaptive"])
def test_calculator_runs_in_the_pipeline_and_verifies_derived_numbers(
    structured_pdf_path, strategy
):
    config = RAGConfig.offline()
    pipeline = build_pipeline(
        replace(config, retrieval=replace(config.retrieval, strategy=strategy))
    )
    pipeline.index(structured_pdf_path)

    result = pipeline.ask("What is the sum of Dense and Hybrid Recall?")

    assert result.answer.startswith("1.54 [C")
    assert result.cited_pages == (2,)
    assert result.metadata["verification_status"] == "passed"
    assert (
        result.metadata["agent_trace"]["verifications"][0]["backend"]
        == "table_calculator"
    )


SYSTEMS = """| System | Recall | Latency (s) |
| --- | --- | --- |
| Dense | 0.71 | 4.2 |
| Hybrid | 0.83 | 5.1 |
| Rerank | 0.89 | 6.8 |"""


def ask_table(question, *texts, **config):
    chunks = [table_chunk(text, page) for page, text in enumerate(texts, start=1)]
    return GroundedGenerator(
        GenerationConfig(**config), FreeText(), table_calculator=True
    ).generate(question, chunks)


class FreeText:
    name = "test/free-text"

    def generate(self, system_prompt, user_prompt):
        return "The model answered. [C1]"


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        ("Which system had the highest recall?", "Rerank: 0.89 [C1]"),
        ("Which system had the lowest latency?", "Dense: 4.2 s [C1]"),
        ("Which had the highest recall, Dense or Hybrid?", "Hybrid: 0.83 [C1]"),
        ("How much higher is Rerank recall than Hybrid recall?", "0.06 [C1]"),
        ("How much lower is Dense latency than Rerank latency?", "2.6 s [C1]"),
    ],
)
def test_code_compares_the_cells_a_question_names(question, answer):
    result = ask_table(question, SYSTEMS)
    assert result.answer == answer
    assert result.cited_pages == (1,)
    assert result.model_calls == 0


def test_a_tie_names_every_winner():
    table = SYSTEMS.replace("0.83", "0.89")
    result = ask_table("Which system had the highest recall?", table)
    assert result.answer == "Hybrid, Rerank: 0.89 [C1]"


@pytest.mark.parametrize(
    ("question", "texts"),
    [
        ("Which system was the fastest?", [SYSTEMS]),
        ("Which system had the second highest recall?", [SYSTEMS]),
        ("Which system had the highest recall in 2024?", [SYSTEMS]),
        ("Which system had the highest recall and latency?", [SYSTEMS]),
        ("How much higher is Rerank recall than Sparse recall?", [SYSTEMS]),
        (
            "Which system had the highest recall?",
            [SYSTEMS, SYSTEMS + "\n| X | 1 | 1 |"],
        ),
        ("Which system had the highest recall?", [SYSTEMS + "\n| Total | 2.43 | 16 |"]),
        ("Which system had the highest recall?", [SYSTEMS + "\n| Sparse | n/a | 3 |"]),
        ("Which system had the highest recall?", [SYSTEMS + "\n| Sparse | 60% | 3 |"]),
        ("Which system had the highest recall?", ["Rerank had the highest recall."]),
    ],
)
def test_an_unsure_comparison_goes_to_the_model(question, texts):
    result = ask_table(question, *texts)
    assert result.answer == "The model answered. [C1]"
    assert result.model_calls == 1


def test_a_cut_off_table_is_not_compared():
    result = ask_table(
        "Which system had the highest recall?",
        SYSTEMS,
        max_evidence_chars=len(SYSTEMS) - 5,
    )
    assert result.model_calls == 1
