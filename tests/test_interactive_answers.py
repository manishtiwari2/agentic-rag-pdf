"""Interactive questions with the same wording as the live demo regression."""

import asyncio
import json
from dataclasses import replace

import pytest

from src.agents.conflicts import CONFLICT_SYSTEM_PROMPT
from src.agents.planner import PLANNER_SYSTEM_PROMPT
from src.agents.text import is_yes_no, missing_question_numbers
from src.agents.verifier import VERIFIER_SYSTEM_PROMPT
from src.api.settings import Settings
from src.call_budget import question_calls
from src.chat.session import ChatSession, LLMRewriter, Turn
from src.chunking.base import Chunk
from src.config import RAGConfig
from src.generation.generator import GroundedGenerator
from src.generation.prompts import (
    ABSTENTION_SENTENCE,
    SYSTEM_PROMPT,
    VALUE_RETRY_SYSTEM_PROMPT,
)
from src.pipeline import build_pipeline
from src.reranking.reranker import build_reranker
from src.retrieval.embeddings import build_embedder
from src.retrieval.retriever import RetrievedChunk
from tests.pdf_fixtures import text_pdf
from tests.test_api import (
    QUESTION,
    client,
    finish_jobs,
    question_events,
    sign_in,
    upload,
)
from tests.test_api import settings  # noqa: F401 - pytest fixture


class Model:
    name = "test/model"

    def __init__(self, answer, verdict="SUPPORTED"):
        self.answer = answer
        self.verdict = verdict
        self.calls = []

    def generate(self, system_prompt, user_prompt):
        self.calls.append(system_prompt)
        if system_prompt == PLANNER_SYSTEM_PROMPT:
            return json.dumps({"question_type": "factual", "sub_queries": []})
        if system_prompt == VERIFIER_SYSTEM_PROMPT:
            return json.dumps({"verdict": self.verdict, "unsupported_claims": []})
        return self.answer


def resume_pipeline(tmp_path, model):
    config = Settings("db", "redis", "test").rag_config()
    offline = RAGConfig.offline()
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(
        text_pdf(
            "Relevant Coursework: Data Structures and Algorithms, Database Management.\n"
            "GPA: 8.20. The student developed an automated document search system.",
            pages=1,
        )
    )
    pipeline = build_pipeline(
        config,
        backend=model,
        embedder=build_embedder(offline.embedding),
        reranker=build_reranker(offline.reranking),
    )
    pipeline.index(pdf)
    return pipeline


def test_coursework_with_low_word_overlap_can_be_verified(tmp_path):
    model = Model("Data Structures and Algorithms, Database Management. [C1]")
    result = resume_pipeline(tmp_path, model).ask(
        "what are coursework, candidate have studied"
    )
    assert not result.abstained
    assert result.cited_pages == (1,)
    assert len(model.calls) == 2
    assert model.calls[-1] == VERIFIER_SYSTEM_PROMPT


def test_simple_gpa_uses_only_generation_and_verification(tmp_path):
    model = Model("GPA: 8.20 [C1]")
    result = resume_pipeline(tmp_path, model).ask("what is the GPA")
    assert not result.abstained
    assert len(model.calls) == 2


def test_weak_overlap_does_not_release_an_unsupported_answer(tmp_path):
    model = Model("A scholarship was awarded. [C1]", verdict="UNSUPPORTED")
    result = resume_pipeline(tmp_path, model).ask("what is main achivements")
    assert result.abstained
    assert not result.citations
    assert model.calls[-1] == VERIFIER_SYSTEM_PROMPT


def test_formatting_previous_answer_preserves_the_citation_without_model_calls(
    tmp_path,
):
    model = Model("GPA: 8.20 [C1]\n- Data Structures and Algorithms [C1]")
    session = ChatSession(resume_pipeline(tmp_path, model))
    previous = session.ask("what is the GPA")
    before = len(model.calls)
    result = session.ask("format the previous response in better manner")
    assert not result.abstained
    assert result.citations == previous.citations
    assert "8.20" in result.answer
    assert "\n\n• Data Structures" in result.answer
    assert len(model.calls) == before


def test_formatting_keeps_bold_labels_of_a_bullet_answer(tmp_path):
    model = Model(
        "The skills are listed below. [C1]\n- **Languages:** Python, Java [C1]"
    )
    session = ChatSession(resume_pipeline(tmp_path, model))
    session.ask("what are the skills")
    result = session.ask("format the previous response in better manner")
    assert "• **Languages:** Python, Java [C1]" in result.answer


def test_standalone_follow_up_does_not_call_rewriter():
    model = Model("wrong rewrite")
    question = "what are the projects user have built"
    history = [Turn("what is the GPA", "what is the GPA", "GPA: 8.20 [C1]")]
    rewrite = LLMRewriter(model).rewrite(question, history)
    assert rewrite.standalone == question
    assert not model.calls


def test_uncited_answer_is_not_released(tmp_path):
    model = Model("GPA: 8.20")
    result = resume_pipeline(tmp_path, model).ask("what is the GPA")
    assert result.abstained
    assert not result.citations
    assert len(model.calls) <= 2


def test_uncited_first_draft_gets_a_cited_retry_and_verification(tmp_path):
    class RetryModel(Model):
        def generate(self, system_prompt, user_prompt):
            if self.calls and system_prompt != VERIFIER_SYSTEM_PROMPT:
                self.answer = "GPA: 8.20 [C1]"
            return super().generate(system_prompt, user_prompt)

    model = RetryModel("GPA: 8.20")
    result = resume_pipeline(tmp_path, model).ask("what is the GPA")
    assert not result.abstained
    assert result.cited_pages == (1,)
    assert len(model.calls) == 3
    assert model.calls[0] != model.calls[1]
    assert model.calls[-1] == VERIFIER_SYSTEM_PROMPT


class ValueRetryModel(Model):
    """Gives ``retry`` when asked for the value again."""

    def __init__(self, answer, retry):
        super().__init__(answer)
        self.retry = retry

    def generate(self, system_prompt, user_prompt):
        if system_prompt == VALUE_RETRY_SYSTEM_PROMPT:
            self.answer = self.retry
            assert user_prompt.endswith("for example: value [C1]\n\nAnswer:")
        return super().generate(system_prompt, user_prompt)


@pytest.mark.parametrize("draft", ["The GPA is [C1].", "The courses are: [C1]"])
def test_a_marker_in_place_of_the_value_is_asked_again(tmp_path, draft):
    model = ValueRetryModel(draft, "8.20 [C1]")
    result = resume_pipeline(tmp_path, model).ask("what is the GPA")
    assert result.answer == "8.20 [C1]"
    assert result.cited_pages == (1,)
    assert model.calls[1:] == [VALUE_RETRY_SYSTEM_PROMPT, VERIFIER_SYSTEM_PROMPT]


def test_a_value_retry_that_refuses_is_a_refusal(tmp_path):
    model = ValueRetryModel("The GPA is [C1].", ABSTENTION_SENTENCE)
    result = resume_pipeline(tmp_path, model).ask("what is the GPA")
    assert result.abstained
    assert not result.citations


def test_an_answer_with_its_value_is_not_asked_again(tmp_path):
    model = Model("The GPA is 8.20 [C1].")
    resume_pipeline(tmp_path, model).ask("what is the GPA")
    assert VALUE_RETRY_SYSTEM_PROMPT not in model.calls


def test_no_value_retry_when_only_the_verifier_call_is_left(tmp_path):
    model = Model("The GPA is [C1].")
    with question_calls(2):
        resume_pipeline(tmp_path, model).ask("what is the GPA")
    assert VALUE_RETRY_SYSTEM_PROMPT not in model.calls


class RefusingModel(Model):
    """Refuses first, then gives ``retry`` when reminded to write the value."""

    def __init__(self, retry):
        super().__init__(ABSTENTION_SENTENCE)
        self.retry = retry

    def generate(self, system_prompt, user_prompt):
        if user_prompt.endswith("for example: value [C1]\n\nAnswer:"):
            self.answer = self.retry
        return super().generate(system_prompt, user_prompt)


def ask_about_a_marker(model, question):
    chunk = Chunk("c1", "d", "PAGEMARKER01\n\nThe component ranks passages.", (1,))
    generator = GroundedGenerator(backend=model, retry_incomplete=True)
    return generator.generate(question, [RetrievedChunk(chunk, 1.0, 1)])


@pytest.mark.parametrize(
    ("retry", "refused"),
    [("PAGEMARKER01 [C1]", False), (ABSTENTION_SENTENCE, True)],
)
def test_a_refusal_about_a_shown_code_is_asked_once_more(retry, refused):
    model = RefusingModel(retry)
    result = ask_about_a_marker(model, "Which identifier is on PAGEMARKER01?")
    assert result.abstained is refused
    assert result.cited_pages == (() if refused else (1,))
    assert model.calls == [SYSTEM_PROMPT, SYSTEM_PROMPT]
    assert result.model_calls == 2


@pytest.mark.parametrize(
    "question", ["Which identifier is on PAGEMARKER99?", "Who wrote the passage?"]
)
def test_a_refusal_without_a_shown_code_is_not_asked_again(question):
    model = RefusingModel("PAGEMARKER01 [C1]")
    assert ask_about_a_marker(model, question).abstained
    assert model.calls == [SYSTEM_PROMPT]


def test_missing_number_still_prevents_generation(tmp_path):
    model = Model("A scholarship was awarded. [C1]")
    result = resume_pipeline(tmp_path, model).ask("what was the GPA in 2099")
    assert result.abstained
    assert not model.calls


@pytest.mark.parametrize(
    ("question", "evidence", "missing"),
    [
        ("What is the payload of site 2?", "Site 02 carries 102 kg.", ()),
        ("What is the payload of SITE-02?", "SITE-01 carries 101 kg.", ("02",)),
        ("Summarize the project in 3 bullets.", "The project has 48 sensors.", ()),
        ("Explain it in at most 50 words.", "The project has 48 sensors.", ()),
        ("Which team finished with 40 points?", "Team A finished first.", ("40",)),
        ("What was the ratio in 0.5 steps?", "The ratio was 5.", ("0.5",)),
    ],
)
def test_only_document_numbers_are_required(question, evidence, missing):
    assert missing_question_numbers(question, evidence) == missing


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Did the project have 60 sensors?", True),
        ("Was the GPA 9?", True),
        ("What was the GPA in 2099?", False),
        ("Do you know the GPA in 2099?", False),
        ("Is it known how many sensors failed in 2099?", False),
    ],
)
def test_yes_no_questions(question, expected):
    assert is_yes_no(question) is expected


def test_a_wrong_number_in_a_yes_no_question_can_be_corrected(tmp_path):
    model = Model("No, the GPA was 8.20. [C1]")
    result = resume_pipeline(tmp_path, model).ask("Was the student GPA 9?")
    assert not result.abstained
    assert result.cited_pages == (1,)
    assert model.calls[-1] == VERIFIER_SYSTEM_PROMPT


def test_a_yes_no_answer_the_verifier_rejects_is_refused(tmp_path):
    model = Model("Yes, the GPA was 9. [C1]", verdict="UNSUPPORTED")
    result = resume_pipeline(tmp_path, model).ask("Was the student GPA 9?")
    assert result.abstained
    assert VERIFIER_SYSTEM_PROMPT in model.calls


def test_a_summary_with_a_bullet_count_is_answered(tmp_path):
    model = Model("- GPA: 8.20 [C1]")
    result = resume_pipeline(tmp_path, model).ask(
        "Summarize the resume in 3 bullets with citations."
    )
    assert not result.abstained
    assert model.calls[-1] == VERIFIER_SYSTEM_PROMPT


@pytest.mark.parametrize(
    ("verdict", "refused"), [("SUPPORTED", False), ("UNSUPPORTED", True)]
)
def test_only_the_models_part_of_a_versioned_answer_is_checked(
    tmp_path, verdict, refused
):
    seen = []

    class VersionModel(Model):
        def generate(self, system_prompt, user_prompt):
            if system_prompt == CONFLICT_SYSTEM_PROMPT:
                return json.dumps({"conflicts": [{"pair": 1, "kind": "number"}]})
            if system_prompt == VERIFIER_SYSTEM_PROMPT:
                seen.append(user_prompt)
            return super().generate(system_prompt, user_prompt)

    offline = RAGConfig.offline()
    pipeline = build_pipeline(
        Settings("db", "redis", "test").rag_config(),
        backend=VersionModel("The current warranty is 18 months. [C1]", verdict),
        embedder=build_embedder(offline.embedding),
        reranker=build_reranker(offline.reranking),
    )
    paths = []
    for year, months in ((2024, 12), (2025, 18)):
        path = tmp_path / f"policy-{year}.pdf"
        text = f"The warranty period for the sensor is {months} months."
        path.write_bytes(text_pdf(text, pages=1))
        paths.append(path)
    versions = {"policy-2024.pdf": "2024-01-01", "policy-2025.pdf": "2025-01-01"}
    pipeline.index_documents(paths, versions=versions)
    result = pipeline.ask("What is the current warranty?")
    assert result.abstained is refused
    assert "18 months" in seen[0]
    assert "12" not in seen[0] and "Note:" not in seen[0]
    if not refused:
        assert "Note: policy-2024.pdf" in result.answer
        assert "12" in result.answer
        assert len(result.citations) == 2


def test_format_previous_response_through_persisted_chat(settings, engine):  # noqa: F811 - fixture
    config = replace(settings, daily_questions=10)
    with client(config, engine) as browser:
        token = sign_in(browser)
        job = upload(browser, token).json()["job_id"]
        asyncio.run(finish_jobs(config.redis_url))
        version = browser.get(f"/jobs/{job}").json()["result_version_id"]
        first = question_events(
            browser.post(
                "/ask",
                headers=token,
                json={
                    "question": QUESTION,
                    "version_ids": [version],
                },
            )
        )[-1][1]
        assert first["citations"]
        reply = question_events(
            browser.post(
                "/ask",
                headers=token,
                json={
                    "question": "format the previous response in better manner",
                    "version_ids": [version],
                    "chat_id": first["chat_id"],
                },
            )
        )[-1][1]
        assert not reply["abstained"]
        assert reply["citations"] == first["citations"]
