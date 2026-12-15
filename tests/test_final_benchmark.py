"""The final test set rules (DD-105): licences, document count and question mix."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from src.benchmark.manifest import DocumentEntry, Manifest
from src.benchmark.schema import Question
from src.benchmark.validate import check_final_set, validate_benchmark

FINAL = Path("benchmark-final")


def entry(name: str, **overrides) -> DocumentEntry:
    base = DocumentEntry(
        filename=name, title=name, category="research_paper", pages=5,
        source_url="https://example.org/" + name, license="CC-BY-4.0",
        redistributable=True, sha256="a" * 64, retrieved="2026-12-15",
    )
    return replace(base, **overrides)


def manifest(count: int = 10) -> Manifest:
    return Manifest({f"d{i}.pdf": entry(f"d{i}.pdf") for i in range(count)})


def question(index: int, kind: str, split: str) -> Question:
    unanswerable = kind == "unanswerable"
    return Question(
        id=f"q{index}", document=f"d{index % 10}.pdf", question="Q?",
        answer=None if unanswerable else "A.", evidence_pages=() if unanswerable else (1,),
        question_type=kind, difficulty="easy", split=split,
    )


def full_set() -> list[Question]:
    kinds = ["table"] * 30 + ["figure"] * 20 + ["unanswerable"] * 25 + ["factual"] * 25
    return [question(i, kind, "dev" if i % 2 else "eval") for i, kind in enumerate(kinds)]


def problems(questions, mf) -> str:
    return " | ".join(str(f) for f in check_final_set(questions, mf))


class TestCheckFinalSet:
    def test_a_complete_set_passes(self):
        assert check_final_set(full_set(), manifest()) == []

    def test_a_licence_outside_the_list_is_reported(self):
        mf = manifest()
        mf.add(entry("d0.pdf", license="CC-BY-NC-4.0"))
        assert "d0.pdf [license]" in problems(full_set(), mf)

    def test_a_missing_source_or_checksum_is_reported(self):
        mf = manifest()
        mf.add(entry("d1.pdf", source_url=""))
        mf.add(entry("d2.pdf", sha256=""))
        assert problems(full_set(), mf).count("[manifest]") == 2

    def test_too_few_or_too_many_documents_are_reported(self):
        assert "needs 8 to 12 documents, has 7" in problems(full_set(), manifest(7))
        assert "has 13" in problems(full_set(), manifest(13))

    def test_a_question_on_a_document_with_no_licence_record_is_reported(self):
        questions = full_set() + [replace(question(999, "factual", "dev"), document="other.pdf")]
        assert "other.pdf [document]" in problems(questions, manifest())

    def test_too_few_figure_questions_are_reported(self):
        questions = [q for q in full_set() if q.question_type != "figure"][:100]
        assert "[figure]: needs at least 20, has 0" in problems(questions, manifest())

    def test_a_set_with_one_split_only_is_reported(self):
        questions = [replace(q, split="dev") for q in full_set()]
        assert "no question is in the 'eval' split" in problems(questions, manifest())


class TestCommittedSet:
    def test_the_ten_pdfs_match_their_manifest_and_licences(self):
        mf = Manifest.load(FINAL / "documents_metadata.json")
        assert len(mf) == 10
        assert mf.verify_checksums(FINAL / "documents") == []
        assert all(
            e.license in {"CC-BY-4.0", "public-domain"} and e.redistributable and e.source_url and e.sha256
            for e in mf.entries.values()
        )
        assert all((FINAL / "documents" / name).is_file() for name in mf.entries)

    def test_until_the_gold_is_written_only_question_counts_fail(self):
        result = validate_benchmark(
            FINAL / "questions.json", FINAL / "documents", FINAL / "documents_metadata.json", final=True
        )
        assert result.failures
        assert all(f.question_id == "questions" for f in result.failures)
