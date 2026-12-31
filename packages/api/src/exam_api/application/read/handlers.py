"""Read side: handlers return data and never change state."""

from exam_api.application.read.ports import AnswerReader
from exam_api.application.read.queries import (
    GetAnswer,
    ListAnswers,
    SearchBeginsWith,
    SearchContains,
    SearchExact,
)
from exam_api.domain.answer import AnswerRecord, TextMatch


class QueryHandlers:
    """Handles queries through the read port only."""

    def __init__(self, reader: AnswerReader) -> None:
        self._reader = reader

    def get_answer(self, query: GetAnswer) -> AnswerRecord | None:
        return self._reader.get(query.id, query.answer_text)

    def list_answers(self, query: ListAnswers) -> list[AnswerRecord]:
        return self._reader.list_all()

    def search_begins_with(self, query: SearchBeginsWith) -> list[AnswerRecord]:
        return self._reader.search(query.criteria, TextMatch.BEGINS_WITH)

    def search_contains(self, query: SearchContains) -> list[AnswerRecord]:
        return self._reader.search(query.criteria, TextMatch.CONTAINS)

    def search_exact(self, query: SearchExact) -> list[AnswerRecord]:
        return self._reader.query_exact(query.id, query.answer_text, query.criteria)
