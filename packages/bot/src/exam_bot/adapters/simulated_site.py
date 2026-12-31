"""An exam site simulated in plain Python: no browser, no network.

It is the second ``ExamSite`` adapter. It grades like the sample site does: a verdict for
each option that was selected, and a question is correct only when exactly the right options
were chosen.
"""

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass

from exam_bot.application.ports import AttemptSession, ExamNotFoundError
from exam_bot.domain import (
    ExamNumber,
    ExamQuestion,
    GradedQuestion,
    QuestionKind,
    Selection,
    Verdict,
)


@dataclass(frozen=True, slots=True)
class SimQuestion:
    text: str
    kind: QuestionKind
    options: tuple[str, ...]
    correct: frozenset[str]


class _Session:
    def __init__(self, questions: Sequence[SimQuestion]) -> None:
        self._questions = list(questions)
        self._given: dict[str, Selection] = {}
        self._cursor = 0

    def next_question(self) -> ExamQuestion | None:
        if self._cursor >= len(self._questions):
            return None
        q = self._questions[self._cursor]
        return ExamQuestion(q.text, q.kind, q.options)

    def answer(self, selection: Selection) -> None:
        self._given[self._questions[self._cursor].text] = selection
        self._cursor += 1

    def grade(self) -> list[GradedQuestion]:
        graded = []
        for q in self._questions:
            chosen = self._given[q.text].options
            graded.append(
                GradedQuestion(
                    question=q.text,
                    verdicts=tuple(Verdict(o, is_correct=o in q.correct) for o in chosen),
                    is_correct=set(chosen) == q.correct,
                )
            )
        return graded


class SimulatedSite:
    def __init__(self, exams: Mapping[ExamNumber, Sequence[SimQuestion]]) -> None:
        self._exams = dict(exams)

    @contextmanager
    def open_attempt(self, exam: ExamNumber) -> Iterator[AttemptSession]:
        if exam not in self._exams:
            msg = f"the site has no exam {int(exam)}"
            raise ExamNotFoundError(msg)
        yield _Session(self._exams[exam])


def _q(text: str, kind: QuestionKind, *options: tuple[str, bool]) -> SimQuestion:
    return SimQuestion(
        text, kind, tuple(o for o, _ in options), frozenset(o for o, ok in options if ok)
    )


def sample_exams() -> dict[ExamNumber, list[SimQuestion]]:
    """The same invented exams the sample site serves, so both adapters can be compared."""
    radio, check, boolean = QuestionKind.RADIO, QuestionKind.CHECK, QuestionKind.RADIO_BOOL
    return {
        ExamNumber(1): [
            _q(
                "Which keyword starts the definition of a function in Python?",
                radio,
                ("def", True),
                ("function", False),
                ("fn", False),
            ),
            _q(
                "Which of these are built-in Python collection types?",
                check,
                ("list", True),
                ("dict", True),
                ("queue", False),
            ),
            _q(
                "True or False: a Python list can be changed after it is created.",
                boolean,
                ("True", True),
                ("False", False),
            ),
            _q(
                "What does len([10, 20, 30]) return?",
                radio,
                ("2", False),
                ("3", True),
                ("30", False),
            ),
            _q(
                "Which statements about the with statement are true?",
                check,
                ("It can release a resource such as a file when its block ends", True),
                ("It works with objects that define __enter__ and __exit__", True),
                ("It only works with files", False),
            ),
        ],
        ExamNumber(2): [
            _q(
                "Which status code means that the resource was not found?",
                radio,
                ("200", False),
                ("404", True),
                ("500", False),
            ),
            _q(
                "True or False: a GET request is expected to be safe, meaning read-only.",
                boolean,
                ("True", True),
                ("False", False),
            ),
            _q(
                "Which of these are standard HTTP methods?",
                check,
                ("PUT", True),
                ("DELETE", True),
                ("FETCH", False),
            ),
            _q(
                "Which header names the media type of a message body?",
                radio,
                ("Content-Type", True),
                ("Accept-Language", False),
                ("User-Agent", False),
            ),
        ],
    }
