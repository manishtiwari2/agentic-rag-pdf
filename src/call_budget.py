"""A fixed number of model calls for each question (DD-108).

``run_question`` opens the budget. ``BudgetedBackend`` counts every call the
model gets, so nothing can slip past the cap. Helpers (planner, controller,
conflict detector, rewriter) ask ``can_spend`` first and use their rules when
the call would eat the ones the generator and verifier need.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from .errors import GenerationError


class CallBudgetExceeded(GenerationError):
    """The model was called after the question used all of its calls."""


@dataclass
class CallBudget:
    cap: int
    used: int = 0


_budget: ContextVar[CallBudget | None] = ContextVar("call_budget", default=None)


@contextmanager
def question_calls(cap: int | None):
    """Open the budget for one question. A nested question shares the outer one."""
    if cap is None or _budget.get() is not None:
        yield
        return
    token = _budget.set(CallBudget(cap))
    try:
        yield
    finally:
        _budget.reset(token)


@contextmanager
def unbudgeted():
    """For instrumentation that is not part of the answer (DD-053)."""
    token = _budget.set(None)
    try:
        yield
    finally:
        _budget.reset(token)


def can_spend(calls: int = 1, keep: int = 0) -> bool:
    """Would ``calls`` more calls still leave ``keep`` free? Always true with no budget."""
    budget = _budget.get()
    return budget is None or budget.cap - budget.used - calls >= keep


class BudgetedBackend:
    """Counts each model call against the question's budget, then makes it."""

    def __init__(self, inner) -> None:
        self.inner = inner

    def generate(self, *args, **kwargs):
        budget = _budget.get()
        if budget is not None:
            if budget.used >= budget.cap:
                raise CallBudgetExceeded(f"A question may make at most {budget.cap} model calls.")
            budget.used += 1
        return self.inner.generate(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self.inner, name)
