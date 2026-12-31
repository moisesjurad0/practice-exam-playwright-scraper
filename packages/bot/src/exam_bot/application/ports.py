"""The ports of the bot: the exam site, and the place where answers are kept."""

from contextlib import AbstractContextManager
from typing import Protocol

from exam_bot.domain import ExamKnowledge, ExamNumber, ExamQuestion, Fact, GradedQuestion, Selection


class ExamNotFoundError(LookupError):
    """The site has no exam with that number."""


class SiteError(RuntimeError):
    """The site did not behave the way its adapter was told it would (a page, element or
    structure the adapter expected is not there). The message says what was expected."""


class AttemptSession(Protocol):
    """One attempt in progress on a site: questions come one at a time, then grading."""

    def next_question(self) -> ExamQuestion | None:
        """The next question to answer, or ``None`` when the exam has no more."""
        ...

    def answer(self, selection: Selection) -> None:
        """Choose these options for the question just returned and move on."""
        ...

    def grade(self) -> list[GradedQuestion]:
        """Finish the attempt and return the site's feedback, one entry per question."""
        ...


class ExamSite(Protocol):
    """Knows how to take an attempt on one practice-exam site, and nothing else.

    The use cases, the answering policy and the stores never learn how a site is laid out,
    so supporting another site means writing another adapter and nothing else.
    """

    def open_attempt(self, exam: ExamNumber) -> AbstractContextManager[AttemptSession]:
        """Start an attempt. Raises ``ExamNotFoundError`` for an unknown exam."""
        ...


class AnswerStore(Protocol):
    """Where learned answers live between attempts and between runs."""

    def load(self, exam: ExamNumber) -> ExamKnowledge: ...

    def save(self, exam: ExamNumber, facts: list[Fact]) -> None: ...
