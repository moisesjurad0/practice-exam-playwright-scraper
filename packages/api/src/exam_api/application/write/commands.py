"""Write side: each command says what to change."""

from dataclasses import dataclass

from exam_api.domain.answer import AnswerRecord


@dataclass(frozen=True, slots=True)
class PutAnswer:
    answer: AnswerRecord


@dataclass(frozen=True, slots=True)
class PutAnswers:
    answers: tuple[AnswerRecord, ...]


@dataclass(frozen=True, slots=True)
class DeleteAnswer:
    id: str
    answer_text: str
