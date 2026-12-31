"""One recorded answer to a practice question, and how answers are matched."""

from dataclasses import dataclass, fields, replace
from enum import StrEnum


@dataclass(frozen=True, slots=True)
class AnswerRecord:
    """An answer option of a question.

    The question text is the ``id``; together with ``answer_text`` it is the
    identity of the record, so writing the same pair twice overwrites it.
    """

    id: str
    answer_text: str
    exam_number: int
    question_type: str
    is_correct: bool
    last_modified: str


@dataclass(frozen=True, slots=True)
class AnswerCriteria:
    """Optional constraints on the fields of an answer; ``None`` means "any"."""

    id: str | None = None
    answer_text: str | None = None
    exam_number: int | None = None
    question_type: str | None = None
    is_correct: bool | None = None
    last_modified: str | None = None

    def given(self) -> dict[str, str | int | bool]:
        """The constraints that were actually set, by field name."""
        values = {f.name: getattr(self, f.name) for f in fields(self)}
        return {name: value for name, value in values.items() if value is not None}

    def without_key(self) -> AnswerCriteria:
        """The same constraints minus ``id`` and ``answer_text``."""
        return replace(self, id=None, answer_text=None)


class TextMatch(StrEnum):
    """How the free-text field ``last_modified`` is compared in a search."""

    BEGINS_WITH = "begins_with"
    CONTAINS = "contains"


PREFIX_FIELDS = frozenset({"id", "answer_text"})
EXACT_FIELDS = frozenset({"exam_number", "question_type", "is_correct"})


def matches(record: AnswerRecord, criteria: AnswerCriteria, mode: TextMatch) -> bool:
    """Search semantics, kept from the first version of the API.

    * ``id`` and ``answer_text`` are always prefix filters, in either mode.
    * ``exam_number``, ``question_type`` and ``is_correct`` are exact filters.
    * Any other field (``last_modified``) follows ``mode``.
    * Every given constraint must hold.
    """
    for name, wanted in criteria.given().items():
        actual = getattr(record, name)
        if name in EXACT_FIELDS:
            ok = actual == wanted
        elif name in PREFIX_FIELDS or mode is TextMatch.BEGINS_WITH:
            ok = str(actual).startswith(str(wanted))
        else:
            ok = str(wanted) in str(actual)
        if not ok:
            return False
    return True


def matches_exact(record: AnswerRecord, criteria: AnswerCriteria) -> bool:
    """Every given constraint is an equality."""
    return all(getattr(record, name) == wanted for name, wanted in criteria.given().items())
