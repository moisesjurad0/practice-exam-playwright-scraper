"""The read port: what the query side needs from a store."""

from typing import Protocol

from exam_api.domain.answer import AnswerCriteria, AnswerRecord, TextMatch


class AnswerReader(Protocol):
    """Read side."""

    def get(self, id: str, answer_text: str) -> AnswerRecord | None: ...

    def list_all(self) -> list[AnswerRecord]:
        """Every answer, however many pages the store needs."""
        ...

    def search(self, criteria: AnswerCriteria, mode: TextMatch) -> list[AnswerRecord]:
        """Answers matching every given constraint (see ``domain.answer.matches``)."""
        ...

    def query_exact(
        self, id: str, answer_text: str, criteria: AnswerCriteria
    ) -> list[AnswerRecord]:
        """Answers with this exact key that also equal every other given constraint."""
        ...
