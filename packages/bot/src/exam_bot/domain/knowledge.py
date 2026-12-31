"""Answer Knowledge: what the bot has learned about the options of an exam's questions."""

from collections.abc import Iterable
from dataclasses import dataclass

from exam_bot.domain.exam import ExamNumber, QuestionKind


@dataclass(frozen=True, slots=True)
class Fact:
    """One learned verdict: this option of this question is (not) correct."""

    question: str
    kind: QuestionKind
    option: str
    is_correct: bool


@dataclass(frozen=True, slots=True)
class QuestionKnowledge:
    """A read-only view of what is known about one question."""

    correct: frozenset[str] = frozenset()
    wrong: frozenset[str] = frozenset()


class ExamKnowledge:
    """Aggregate root for the knowledge of one exam.

    Invariant: for a given question, an option is known correct or known wrong, never both.
    A newer verdict replaces an older one. ``learn`` reports only what actually changed, which
    is what makes storing the result idempotent.
    """

    def __init__(self, exam: ExamNumber) -> None:
        self.exam = exam
        self._facts: dict[tuple[str, str], Fact] = {}

    @property
    def question_count(self) -> int:
        return len({question for question, _ in self._facts})

    def about(self, question: str) -> QuestionKnowledge:
        facts = [f for (q, _), f in self._facts.items() if q == question]
        return QuestionKnowledge(
            correct=frozenset(f.option for f in facts if f.is_correct),
            wrong=frozenset(f.option for f in facts if not f.is_correct),
        )

    def learn(self, facts: Iterable[Fact]) -> list[Fact]:
        changes: list[Fact] = []
        for fact in facts:
            if self._facts.get((fact.question, fact.option)) != fact:
                self._facts[(fact.question, fact.option)] = fact
                changes.append(fact)
        return changes

    def facts(self) -> list[Fact]:
        return list(self._facts.values())
