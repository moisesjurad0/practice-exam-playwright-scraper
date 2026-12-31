"""What an exam shows: numbers, kinds of question, the question itself and a choice."""

from dataclasses import dataclass
from enum import StrEnum


class QuestionKind(StrEnum):
    """The three kinds of question the Questions API stores."""

    RADIO = "RADIO"
    CHECK = "CHECK"
    RADIO_BOOL = "RADIO_BOOL"

    @property
    def is_single_choice(self) -> bool:
        return self is not QuestionKind.CHECK


class ExamNumber(int):
    """A positive exam number. Invalid numbers cannot be built."""

    __slots__ = ()

    def __new__(cls, value: int) -> ExamNumber:
        if value < 1:
            msg = f"an exam number must be positive, got {value}"
            raise ValueError(msg)
        return super().__new__(cls, value)


@dataclass(frozen=True, slots=True)
class ExamQuestion:
    """A question as the site presents it: its text, its kind and its options in order."""

    text: str
    kind: QuestionKind
    options: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Selection:
    """The options chosen for one question. Built only through ``of``, which checks the rules."""

    options: tuple[str, ...]

    @classmethod
    def of(cls, question: ExamQuestion, chosen: list[str] | tuple[str, ...]) -> Selection:
        if not chosen:
            msg = "a selection needs at least one option"
            raise ValueError(msg)
        foreign = [option for option in chosen if option not in question.options]
        if foreign:
            msg = f"{foreign[0]!r} is not an option of this question"
            raise ValueError(msg)
        ordered = tuple(option for option in question.options if option in chosen)
        if question.kind.is_single_choice and len(ordered) != 1:
            msg = f"a {question.kind.value} question takes exactly one option"
            raise ValueError(msg)
        return cls(ordered)
