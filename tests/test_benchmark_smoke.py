"""Run a small deterministic benchmark through the same CLI used by operators."""

import json

from src.benchmark.schema import Question, save_questions
from src.cli import main

from .pdf_fixtures import structured_pdf


def test_offline_benchmark_scores_a_citation_and_a_refusal(tmp_path):
    documents = tmp_path / "documents"
    documents.mkdir()
    (documents / "report.pdf").write_bytes(structured_pdf())
    questions = tmp_path / "questions.json"
    save_questions(
        questions,
        [
            Question(
                "q1",
                "report.pdf",
                "What recall did the hybrid system achieve?",
                "0.83",
                (2,),
                "numerical",
                "easy",
                split="dev",
            ),
            Question(
                "q2",
                "report.pdf",
                "When did zebrafish colonize Saturn?",
                None,
                (),
                "unanswerable",
                "easy",
                split="dev",
            ),
        ],
    )
    output = tmp_path / "results"
    assert (
        main(
            [
                "run-benchmark",
                "--system",
                "agentic",
                "--offline",
                "--split",
                "dev",
                "--questions",
                str(questions),
                "--pdf-dir",
                str(documents),
                "--out",
                str(output),
            ]
        )
        == 0
    )
    records = json.loads((output / "per_question.json").read_text(encoding="utf-8"))
    answered, refused = records
    assert answered["cited_pages"] == [2] and not answered["abstained"]
    assert refused["abstained"] and not refused["cited_pages"]
    assert all(record["metrics"]["error_category"] is None for record in records)
