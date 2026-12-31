"""An answer store that keeps everything in memory. For demos, tests and dry runs."""

from exam_bot.domain import ExamKnowledge, ExamNumber, Fact


class InMemoryAnswerStore:
    def __init__(self) -> None:
        self._by_exam: dict[int, list[Fact]] = {}
        self.saves = 0
        """How many times ``save`` was called. Handy to prove a run stored nothing."""

    def load(self, exam: ExamNumber) -> ExamKnowledge:
        knowledge = ExamKnowledge(exam)
        knowledge.learn(self._by_exam.get(int(exam), []))
        return knowledge

    def save(self, exam: ExamNumber, facts: list[Fact]) -> None:
        self.saves += 1
        self._by_exam.setdefault(int(exam), []).extend(facts)

    def facts_of(self, exam: ExamNumber) -> list[Fact]:
        return list(self._by_exam.get(int(exam), []))
