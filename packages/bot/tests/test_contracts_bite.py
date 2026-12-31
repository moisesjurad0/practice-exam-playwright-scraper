"""A contract suite that cannot fail proves nothing: broken adapters must be caught."""

import pytest

from exam_bot.application.ports import AnswerStore
from exam_bot.domain import ExamKnowledge, ExamNumber, Fact
from exam_bot.testing.contracts import AnswerStoreContract


class _ForgetfulStore:
    def load(self, exam: ExamNumber) -> ExamKnowledge:
        return ExamKnowledge(exam)

    def save(self, exam: ExamNumber, facts: list[Fact]) -> None:
        return None


class _BrokenSuite(AnswerStoreContract):
    def make_store(self) -> AnswerStore:
        return _ForgetfulStore()


def test_a_store_that_forgets_what_it_saves_fails_the_contract() -> None:
    with pytest.raises(AssertionError):
        _BrokenSuite().test_what_is_saved_can_be_loaded()
