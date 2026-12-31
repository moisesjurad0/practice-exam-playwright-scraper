"""The write port: what the command side needs from a store."""

from collections.abc import Iterable
from typing import Protocol

from exam_api.domain.answer import AnswerRecord


class AnswerWriter(Protocol):
    """Write side."""

    def put(self, answer: AnswerRecord) -> None:
        """Create the answer, or overwrite the one with the same key."""
        ...

    def put_many(self, answers: Iterable[AnswerRecord]) -> None:
        """Write many answers; any number, not limited to one request."""
        ...

    def delete(self, id: str, answer_text: str) -> None:
        """Remove an answer. An unknown key is not an error."""
        ...
