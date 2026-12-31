"""Write side: handlers change state and return nothing."""

from exam_api.application.write.commands import DeleteAnswer, PutAnswer, PutAnswers
from exam_api.application.write.ports import AnswerWriter


class CommandHandlers:
    """Handles commands through the write port only."""

    def __init__(self, writer: AnswerWriter) -> None:
        self._writer = writer

    def put_answer(self, command: PutAnswer) -> None:
        self._writer.put(command.answer)

    def put_answers(self, command: PutAnswers) -> None:
        self._writer.put_many(command.answers)

    def delete_answer(self, command: DeleteAnswer) -> None:
        self._writer.delete(command.id, command.answer_text)
