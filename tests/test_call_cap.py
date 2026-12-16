"""Tests for DD-108: one question makes at most ``agents.max_model_calls`` model calls.

The model here answers by system prompt, so the planner, the controller, the
generator and the verifier are the real LLM components. Each test checks a
claim a loose cap could satisfy in appearance only:

* **Without the cap the worst path really exceeds 3 calls**, so the cap test is not vacuous.
* **With the cap the total never goes above it**, and the verifier still runs.
* **The backend refuses a call over the cap**, even if a component asks for one.
"""

from __future__ import annotations

import dataclasses
import json

import pytest

from src.agents.evidence import EVIDENCE_SYSTEM_PROMPT
from src.agents.planner import PLANNER_SYSTEM_PROMPT, QUESTION_TYPES
from src.agents.verifier import SUPPORTED, UNSUPPORTED, VERIFIER_SYSTEM_PROMPT
from src.call_budget import BudgetedBackend, CallBudgetExceeded, can_spend, question_calls, unbudgeted
from src.chat.session import LLMRewriter
from src.config import RAGConfig
from src.errors import ConfigurationError
from src.pipeline import AdaptiveRAGPipeline, AgenticRAGPipeline

QUESTION = "What recall did the hybrid system achieve?"
ANSWER = "The hybrid system achieved 0.65 recall. [C1]"


class Model:
    """A model that plans, assesses and verifies by system prompt. The first check fails."""

    name = "test/model"

    def __init__(self):
        self.calls = 0
        self.assessed = 0
        self.verified = 0

    def generate(self, system_prompt, user_prompt):
        self.calls += 1
        if system_prompt == PLANNER_SYSTEM_PROMPT:
            return json.dumps({"question_type": QUESTION_TYPES[0], "sub_queries": ["hybrid recall"]})
        if system_prompt == EVIDENCE_SYSTEM_PROMPT:
            self.assessed += 1
            return json.dumps(
                {"sufficient": self.assessed > 1, "confidence": 0.5, "reason": "r", "next_action": "answer"}
            )
        if system_prompt == VERIFIER_SYSTEM_PROMPT:
            self.verified += 1
            claims = [ANSWER.replace(" [C1]", "")] if self.verified == 1 else []
            return json.dumps(
                {"verdict": UNSUPPORTED if self.verified == 1 else SUPPORTED, "unsupported_claims": claims}
            )
        return ANSWER


class FreshQueries:
    """A refiner that always has a new query."""

    name = "test/fresh"

    def refine(self, question, decision, issued):
        return [f"hybrid recall round {len(issued)}"]


def llm_config(base: RAGConfig, strategy="agentic", cap=3) -> RAGConfig:
    return dataclasses.replace(
        base,
        generation=dataclasses.replace(base.generation, backend="auto", model_id="Qwen/Qwen3-4B-Instruct-2507"),
        retrieval=dataclasses.replace(base.retrieval, strategy=strategy),
        agents=dataclasses.replace(
            base.agents, planner="llm", evidence_controller="llm", verifier="llm", max_model_calls=cap
        ),
    )


def ask(config, pdf, pipeline_class=AgenticRAGPipeline):
    model = Model()
    pipeline = pipeline_class(config, backend=model, refiner=FreshQueries())
    pipeline.index(pdf)
    return model, pipeline.ask(QUESTION)


class TestTheCap:
    def test_without_the_cap_the_worst_path_uses_more_than_three_calls(self, offline_config, structured_pdf_path):
        model, result = ask(llm_config(offline_config, cap=20), structured_pdf_path)
        assert model.calls > 3
        assert result.metadata["model_calls"] + result.metadata["diagnostic_model_calls"] == model.calls

    def test_with_the_cap_one_question_never_makes_more_than_three_calls(self, offline_config, structured_pdf_path):
        model, result = ask(llm_config(offline_config), structured_pdf_path)
        assert model.calls <= 3
        assert result.metadata["model_calls"] == model.calls

    def test_the_helpers_give_way_but_the_verifier_still_runs(self, offline_config, structured_pdf_path):
        model, result = ask(llm_config(offline_config), structured_pdf_path)
        trace = result.metadata["agent_trace"]
        assert model.verified >= 1
        assert result.metadata["verification_status"] != "not_run"
        assert "evidence_controller" in trace["calls_skipped"]

    def test_a_failed_check_is_refused_when_there_is_no_call_left_to_regenerate(
        self, offline_config, structured_pdf_path
    ):
        model, result = ask(llm_config(offline_config), structured_pdf_path)
        assert model.verified == 1
        assert result.abstained
        assert result.metadata["abstention_reason"] == "verification_failed"
        assert "regeneration" in result.metadata["agent_trace"]["calls_skipped"]

    def test_adaptive_does_not_start_a_fallback_it_cannot_finish(self, offline_config, structured_pdf_path):
        model, result = ask(llm_config(offline_config, "adaptive"), structured_pdf_path, AdaptiveRAGPipeline)
        assert model.calls <= 3
        assert result.abstained
        assert result.metadata["stop_reason"] == "model_call_cap"
        assert result.metadata["adaptive_path"] == "first_pass"


class TestTheBackend:
    def test_a_call_over_the_cap_is_refused(self):
        class Echo:
            name = "echo"

            def generate(self, system_prompt, user_prompt):
                return "ok"

        backend = BudgetedBackend(Echo())
        with question_calls(2):
            backend.generate("s", "u")
            backend.generate("s", "u")
            with pytest.raises(CallBudgetExceeded):
                backend.generate("s", "u")
        assert backend.generate("s", "u") == "ok"  # no question, no cap

    def test_a_nested_question_shares_the_outer_budget(self):
        with question_calls(3):
            assert can_spend(3)
            with question_calls(10):
                assert not can_spend(4)

    def test_instrumentation_is_not_counted(self):
        class Echo:
            def generate(self, system_prompt, user_prompt):
                return "ok"

        backend = BudgetedBackend(Echo())
        with question_calls(1):
            with unbudgeted():
                backend.generate("s", "u")
                backend.generate("s", "u")
            backend.generate("s", "u")

    def test_the_rewriter_uses_its_rules_when_the_call_is_needed_later(self):
        class Exploding:
            def generate(self, system_prompt, user_prompt):
                raise AssertionError("the rewriter used a call it had to leave for the answer")

        from src.chat.session import Turn

        history = [Turn(question="What recall?", standalone="What recall?", answer="0.65")]
        with question_calls(3):
            rewrite = LLMRewriter(Exploding(), reserve=3).rewrite("What about its latency?", history)
        assert rewrite.fallback and rewrite.model_calls == 0


class TestTheConfig:
    def test_a_cap_below_two_is_refused(self, offline_config):
        with pytest.raises(ConfigurationError, match="max_model_calls"):
            llm_config(offline_config, cap=1).validate()

    def test_the_cap_changes_the_fingerprint_only_when_it_can_matter(self, offline_config):
        def with_cap(config, cap):
            return dataclasses.replace(config, agents=dataclasses.replace(config.agents, max_model_calls=cap))

        rules = dataclasses.replace(offline_config, retrieval=dataclasses.replace(offline_config.retrieval, strategy="agentic"))
        assert with_cap(rules, 3).fingerprint() == with_cap(rules, 5).fingerprint()
        llm = llm_config(offline_config)
        assert with_cap(llm, 3).fingerprint() != with_cap(llm, 5).fingerprint()
        assert with_cap(llm, 3).fingerprint(for_index=True) == with_cap(llm, 5).fingerprint(for_index=True)
