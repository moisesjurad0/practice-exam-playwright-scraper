"""The main use case: take attempts at an exam, learn from the feedback, do better next time."""

from dataclasses import dataclass

from exam_bot.application.ports import AnswerStore, ExamSite
from exam_bot.domain import (
    AnsweringPolicy,
    Attempt,
    AttemptGraded,
    ExamKnowledge,
    ExamNumber,
    ExamQuestion,
    Score,
    Selection,
)


@dataclass(frozen=True, slots=True)
class AttemptResult:
    number: int
    score: Score
    new_facts: int
    """How many verdicts this attempt taught that were not known before."""


@dataclass(frozen=True, slots=True)
class LearningReport:
    attempts: tuple[AttemptResult, ...]

    @property
    def final_score(self) -> Score:
        return self.attempts[-1].score

    @property
    def mastered(self) -> bool:
        return self.final_score.is_perfect


class PlayAttempt:
    """One attempt: answer every question with the policy, then take the site's grading."""

    def __init__(self, site: ExamSite, policy: AnsweringPolicy) -> None:
        self._site = site
        self._policy = policy

    def __call__(self, exam: ExamNumber, number: int, knowledge: ExamKnowledge) -> AttemptGraded:
        answered: list[tuple[ExamQuestion, Selection]] = []
        with self._site.open_attempt(exam) as session:
            while (question := session.next_question()) is not None:
                selection = self._policy.choose(question, knowledge)
                session.answer(selection)
                answered.append((question, selection))
            feedback = session.grade()
        attempt = Attempt.start(exam, number, questions_total=len(answered))
        for question, selection in answered:
            attempt.answer(question, selection)
        return attempt.grade(feedback)


class LearnExam:
    """Repeat attempts until the score is perfect or the attempt limit is reached.

    After each attempt only the verdicts that were new are stored, so running it again
    on a learned exam stores nothing.
    """

    def __init__(
        self,
        site: ExamSite,
        store: AnswerStore,
        policy: AnsweringPolicy,
        max_attempts: int = 5,
    ) -> None:
        if max_attempts < 1:
            msg = "it needs at least one attempt"
            raise ValueError(msg)
        self._play = PlayAttempt(site, policy)
        self._store = store
        self._max_attempts = max_attempts

    def __call__(self, exam: ExamNumber) -> LearningReport:
        knowledge = self._store.load(exam)
        results: list[AttemptResult] = []
        for number in range(1, self._max_attempts + 1):
            graded = self._play(exam, number, knowledge)
            changes = knowledge.learn(graded.facts)
            if changes:
                self._store.save(exam, changes)
            results.append(AttemptResult(number, graded.score, len(changes)))
            if graded.score.is_perfect:
                break
        return LearningReport(tuple(results))
