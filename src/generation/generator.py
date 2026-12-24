"""Grounded answer generation (ARCHITECTURE.md section 15).

The generator is the only component that calls a model, and it calls it for one
thing: reading passages and writing a sentence. Everything around that -- which
passages become evidence, what the markers mean, which pages those markers point
to, whether the result counts as an abstention -- is deterministic code
(DD-018).
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field, replace

from ..agents.text import missing_question_terms
from ..call_budget import BudgetedBackend, can_spend
from ..config import GenerationConfig
from ..retrieval.retriever import RetrievedChunk
from .abstention import AbstentionVerdict, detect_abstention
from .backends import LLMBackend, build_backend
from .citations import Citation, CitationResolution, resolve_citations
from .evidence import EvidenceItem, build_evidence, evidence_blocks
from .prompts import (
    ABSTENTION_SENTENCE,
    CITATION_RETRY_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    TABLE_SYSTEM_PROMPT,
    VALUE_RETRY_SYSTEM_PROMPT,
    build_table_prompt,
    build_user_prompt,
    build_value_retry_prompt,
)
from .table_calculator import (
    TableCalculation,
    calculate,
    compare_named,
    operation_for,
    prompt_tables,
)

#: "The identifier is [C1]": a marker stands where the value should be (DD-119).
_MARKER_AS_VALUE = re.compile(r"\b(?:is|are|was|were)\s*:?\s*\[C\d", re.IGNORECASE)
#: A code such as PAGEMARKER01 or INV-2024 (DD-122).
_CODE = re.compile(r"\b[A-Z]{2,}[-_]?\d+\b")


@dataclass(frozen=True)
class GeneratedAnswer:
    """An answer with the evidence and citations behind it."""

    answer: str
    raw_answer: str
    citations: tuple[Citation, ...]
    evidence: tuple[EvidenceItem, ...]
    abstained: bool
    abstention_reason: str
    dropped_markers: tuple[int, ...] = ()
    fabricated_page_mentions: tuple[str, ...] = ()
    backend: str = ""
    latency_s: float = 0.0
    metadata: dict[str, object] = field(default_factory=dict)
    model_calls: int = 0
    calculation: TableCalculation | None = None

    @property
    def cited_pages(self) -> tuple[int, ...]:
        return tuple(sorted({page for c in self.citations for page in c.pages}))

    def to_record(self) -> dict[str, object]:
        return {
            "answer": self.answer,
            "raw_answer": self.raw_answer,
            "abstained": self.abstained,
            "abstention_reason": self.abstention_reason,
            "citations": [c.to_record() for c in self.citations],
            "cited_pages": list(self.cited_pages),
            "dropped_markers": list(self.dropped_markers),
            "fabricated_page_mentions": list(self.fabricated_page_mentions),
            "evidence": [e.to_record() for e in self.evidence],
            "backend": self.backend,
            "latency_s": round(self.latency_s, 3),
            **self.metadata,
        }


class GroundedGenerator:
    """Builds the evidence prompt, calls the backend, resolves the citations."""

    def __init__(
        self,
        config: GenerationConfig | None = None,
        backend: LLMBackend | None = None,
        *,
        hint_missing_terms: bool = False,
        table_calculator: bool = False,
        retry_incomplete: bool = False,
    ) -> None:
        self.config = config or GenerationConfig()
        backend = backend or build_backend(self.config)
        # The one backend every component shares, so every call is counted (DD-108).
        self.backend = (
            backend
            if isinstance(backend, BudgetedBackend)
            else BudgetedBackend(backend)
        )
        self.hint_missing_terms = hint_missing_terms
        self.table_calculator = table_calculator
        self.retry_incomplete = retry_incomplete

    def generate(
        self, question: str, retrieved: list[RetrievedChunk]
    ) -> GeneratedAnswer:
        started = time.perf_counter()
        evidence = build_evidence(retrieved, self.config)

        if not evidence:
            # Nothing was retrieved, so there is nothing to reason about. The
            # model is not consulted: asking it to answer with no evidence is
            # asking it to answer from memory, which is the failure mode the
            # whole system is built to avoid.
            return self._refusal(
                evidence=(),
                reason="no_evidence",
                latency=time.perf_counter() - started,
            )

        blocks = evidence_blocks(evidence)
        missing = (
            missing_question_terms(question, "\n".join(text for _, text in blocks))
            if self.hint_missing_terms
            else ()
        )
        hint = {"missing_question_terms": list(missing)} if missing else {}
        operation = operation_for(question) if self.table_calculator else None
        if operation:
            answer = self._calculate(
                question, evidence, operation, started, bool(missing)
            )
            answer.metadata.update(hint)
            return answer
        compared = compare_named(question, evidence) if self.table_calculator else None
        if compared:
            return self._calculated(compared, evidence, started)
        prompt = build_user_prompt(question, blocks, missing_terms=missing)
        raw = self.backend.generate(SYSTEM_PROMPT, prompt)

        resolution = resolve_citations(raw, evidence)
        verdict = detect_abstention(resolution.answer)
        model_calls = 1
        uncited = not resolution.citations
        # The model can refuse although the code it was asked about is shown.
        refused_code = verdict.abstained and not set(
            _CODE.findall(question)
        ).isdisjoint(_CODE.findall("\n".join(text for _, text in blocks)))
        broken = not verdict.abstained and (
            uncited or _MARKER_AS_VALUE.search(resolution.answer)
        )
        if self.retry_incomplete and (refused_code or broken) and can_spend(1, keep=1):
            reminded = build_value_retry_prompt(prompt)
            if refused_code:
                raw = self.backend.generate(SYSTEM_PROMPT, reminded)
            elif uncited:
                raw = self.backend.generate(CITATION_RETRY_SYSTEM_PROMPT, prompt)
            else:
                raw = self.backend.generate(VALUE_RETRY_SYSTEM_PROMPT, reminded)
            resolution = resolve_citations(raw, evidence)
            verdict = detect_abstention(resolution.answer)
            model_calls += 1

        if verdict.abstained:
            # A refusal cites nothing. Keeping citations on it would let a
            # citation metric score a system that answered nothing.
            refusal = self._refusal(
                evidence=tuple(evidence),
                reason=verdict.reason,
                latency=time.perf_counter() - started,
                raw=raw,
                resolution=resolution,
            )
            refusal.metadata.update(hint)
            return replace(refusal, model_calls=model_calls)

        return GeneratedAnswer(
            answer=resolution.answer,
            raw_answer=raw,
            citations=resolution.citations,
            evidence=tuple(evidence),
            abstained=False,
            abstention_reason="",
            dropped_markers=resolution.dropped_markers,
            fabricated_page_mentions=resolution.fabricated_page_mentions,
            backend=self.backend.name,
            latency_s=time.perf_counter() - started,
            model_calls=model_calls,
            metadata={
                "evidence_count": len(evidence),
                "uncited": not resolution.has_citations,
                **hint,
            },
        )

    def _calculate(
        self,
        question: str,
        evidence: list[EvidenceItem],
        operation: str,
        started: float,
        missing: bool,
    ) -> GeneratedAnswer:
        tables = prompt_tables(evidence)
        if operation == "ambiguous" or not tables or missing:
            return self._refusal(
                tuple(evidence),
                "no_grounded_table_operands",
                time.perf_counter() - started,
            )
        prompt = build_table_prompt(
            question, operation, [table.to_record() for table in tables]
        )
        raw = self.backend.generate(TABLE_SYSTEM_PROMPT, prompt)
        calculation = calculate(operation, raw, tables)
        if calculation is None:
            return self._refusal(
                tuple(evidence),
                "invalid_table_operands",
                time.perf_counter() - started,
                raw=raw,
            )
        return self._calculated(calculation, evidence, started, raw)

    def _calculated(
        self,
        calculation: TableCalculation,
        evidence: list[EvidenceItem],
        started: float,
        raw: str | None = None,
    ) -> GeneratedAnswer:
        """An answer code worked out. ``raw`` is the model's cell choice, if any."""
        resolution = resolve_citations(calculation.answer(), evidence)
        return GeneratedAnswer(
            answer=resolution.answer,
            raw_answer=resolution.answer if raw is None else raw,
            citations=resolution.citations,
            evidence=tuple(evidence),
            abstained=False,
            abstention_reason="",
            backend=self.backend.name,
            latency_s=time.perf_counter() - started,
            model_calls=int(raw is not None),
            calculation=calculation,
            metadata={
                "evidence_count": len(evidence),
                "table_calculation": calculation.to_record(),
            },
        )

    # -- helpers ------------------------------------------------------------

    def _refusal(
        self,
        evidence: tuple[EvidenceItem, ...],
        reason: str,
        latency: float,
        raw: str | None = None,
        resolution: CitationResolution | None = None,
    ) -> GeneratedAnswer:
        return GeneratedAnswer(
            answer=ABSTENTION_SENTENCE,
            raw_answer=raw if raw is not None else ABSTENTION_SENTENCE,
            citations=(),
            evidence=evidence,
            abstained=True,
            abstention_reason=reason,
            dropped_markers=resolution.dropped_markers if resolution else (),
            fabricated_page_mentions=(
                resolution.fabricated_page_mentions if resolution else ()
            ),
            backend=self.backend.name,
            latency_s=latency,
            model_calls=int(raw is not None),
            metadata={
                "evidence_count": len(evidence),
                "patterns_version": AbstentionVerdict(True).patterns_version,
            },
        )
