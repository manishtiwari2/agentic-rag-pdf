"""Interactive questions with the same wording as the live demo regression."""

import asyncio
import json
from dataclasses import replace

from src.agents.planner import PLANNER_SYSTEM_PROMPT
from src.agents.verifier import VERIFIER_SYSTEM_PROMPT
from src.api.settings import Settings
from src.chat.session import ChatSession, LLMRewriter, Turn
from src.config import RAGConfig
from src.pipeline import build_pipeline
from src.reranking.reranker import build_reranker
from src.retrieval.embeddings import build_embedder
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
    model = Model("The skills are listed below. [C1]\n- **Languages:** Python, Java [C1]")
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


def test_missing_number_still_prevents_generation(tmp_path):
    model = Model("A scholarship was awarded. [C1]")
    result = resume_pipeline(tmp_path, model).ask("what was the GPA in 2099")
    assert result.abstained
    assert not model.calls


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
