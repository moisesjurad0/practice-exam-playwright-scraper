"""In-memory store: for local runs and the end-to-end test. Not persistent."""

from collections.abc import Iterable

from exam_api.domain.answer import AnswerCriteria, AnswerRecord, TextMatch, matches, matches_exact


class InMemoryAnswerStore:
    """Implements both ports with a dict keyed like the DynamoDB table."""

    def __init__(self) -> None:
        self._records: dict[tuple[str, str], AnswerRecord] = {}

    def put(self, answer: AnswerRecord) -> None:
        self._records[(answer.id, answer.answer_text)] = answer

    def put_many(self, answers: Iterable[AnswerRecord]) -> None:
        for answer in answers:
            self.put(answer)

    def delete(self, id: str, answer_text: str) -> None:
        self._records.pop((id, answer_text), None)

    def get(self, id: str, answer_text: str) -> AnswerRecord | None:
        return self._records.get((id, answer_text))

    def list_all(self) -> list[AnswerRecord]:
        return list(self._records.values())

    def search(self, criteria: AnswerCriteria, mode: TextMatch) -> list[AnswerRecord]:
        return [r for r in self._records.values() if matches(r, criteria, mode)]

    def query_exact(
        self, id: str, answer_text: str, criteria: AnswerCriteria
    ) -> list[AnswerRecord]:
        record = self.get(id, answer_text)
        if record is None or not matches_exact(record, criteria.without_key()):
            return []
        return [record]
