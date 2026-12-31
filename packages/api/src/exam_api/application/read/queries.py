"""Read side: each query says what to look up."""

from dataclasses import dataclass

from exam_api.domain.answer import AnswerCriteria


@dataclass(frozen=True, slots=True)
class GetAnswer:
    id: str
    answer_text: str


@dataclass(frozen=True, slots=True)
class ListAnswers:
    pass


@dataclass(frozen=True, slots=True)
class SearchBeginsWith:
    criteria: AnswerCriteria


@dataclass(frozen=True, slots=True)
class SearchContains:
    criteria: AnswerCriteria


@dataclass(frozen=True, slots=True)
class SearchExact:
    id: str
    answer_text: str
    criteria: AnswerCriteria
