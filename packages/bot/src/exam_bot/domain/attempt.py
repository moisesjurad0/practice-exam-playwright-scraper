"""An attempt: one pass through an exam, from the first answer to the graded result."""

from dataclasses import dataclass, field

from exam_bot.domain.exam import ExamNumber, ExamQuestion, Selection
from exam_bot.domain.feedback import GradedQuestion
from exam_bot.domain.knowledge import Fact


@dataclass(frozen=True, slots=True)
class Score:
    correct: int
    total: int

    @property
    def percent(self) -> int:
        return round(100 * self.correct / self.total) if self.total else 0

    @property
    def is_perfect(self) -> bool:
        return self.total > 0 and self.correct == self.total


@dataclass(frozen=True, slots=True)
class AttemptGraded:
    """Domain event: an attempt was graded, and here is what it taught us."""

    attempt_number: int
    score: Score
    facts: tuple[Fact, ...]


@dataclass
class Attempt:
    """Aggregate root.

    Invariants: a question is answered once; nothing changes after grading; grading needs
    every question answered and happens once.
    """

    exam: ExamNumber
    number: int
    questions_total: int
    _answers: dict[str, tuple[ExamQuestion, Selection]] = field(default_factory=dict)
    _graded: bool = False

    @classmethod
    def start(cls, exam: ExamNumber, number: int, questions_total: int) -> Attempt:
        return cls(exam, number, questions_total)

    def answer(self, question: ExamQuestion, selection: Selection) -> None:
        self._ensure_open()
        if question.text in self._answers:
            msg = f"question {question.text!r} was already answered"
            raise ValueError(msg)
        self._answers[question.text] = (question, selection)

    def grade(self, feedback: list[GradedQuestion]) -> AttemptGraded:
        self._ensure_open()
        if len(self._answers) != self.questions_total:
            msg = (
                f"grading needs all {self.questions_total} questions answered, "
                f"got {len(self._answers)}"
            )
            raise ValueError(msg)
        facts: list[Fact] = []
        correct = 0
        for graded in feedback:
            question, selection = self._answers[graded.question]
            facts.extend(
                Fact(question.text, question.kind, v.option, is_correct=v.is_correct)
                for v in graded.verdicts
            )
            if graded.is_correct:
                correct += 1
                # Exactly the right options were chosen, so every other option is wrong.
                facts.extend(
                    Fact(question.text, question.kind, option, is_correct=False)
                    for option in question.options
                    if option not in selection.options
                )
        self._graded = True
        return AttemptGraded(self.number, Score(correct, self.questions_total), tuple(facts))

    def _ensure_open(self) -> None:
        if self._graded:
            msg = "the attempt was already graded"
            raise ValueError(msg)
