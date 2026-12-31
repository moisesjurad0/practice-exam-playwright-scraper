"""Answering strategy: how the bot picks options for a question. A domain policy, swappable."""

import random
from typing import Protocol

from exam_bot.domain.exam import ExamQuestion, QuestionKind, Selection
from exam_bot.domain.knowledge import ExamKnowledge


class Guesser(Protocol):
    """Picks among options nothing is known about. Replaceable, so tests are deterministic."""

    def pick(self, kind: QuestionKind, options: tuple[str, ...]) -> tuple[str, ...]: ...


class FirstOptionGuesser:
    """Always the first option. Deterministic, and wrong often enough to show learning."""

    def pick(self, kind: QuestionKind, options: tuple[str, ...]) -> tuple[str, ...]:
        return options[:1]


class SeededRandomGuesser:
    """Random but repeatable: one option for single choice, a non-empty subset otherwise."""

    def __init__(self, seed: int) -> None:
        self._random = random.Random(seed)  # noqa: S311 - not cryptography

    def pick(self, kind: QuestionKind, options: tuple[str, ...]) -> tuple[str, ...]:
        if kind.is_single_choice:
            return (self._random.choice(options),)
        size = self._random.randint(1, len(options))
        chosen = set(self._random.sample(options, size))
        return tuple(option for option in options if option in chosen)


class AnsweringPolicy(Protocol):
    def choose(self, question: ExamQuestion, knowledge: ExamKnowledge) -> Selection: ...


class GuessOnly:
    """Ignores knowledge. This is the bot without learning."""

    def __init__(self, guesser: Guesser) -> None:
        self._guesser = guesser

    def choose(self, question: ExamQuestion, knowledge: ExamKnowledge) -> Selection:
        return Selection.of(question, self._guesser.pick(question.kind, question.options))


class KnowledgeFirst:
    """Use what is known, eliminate what is known wrong, guess only among the rest.

    Every attempt that still has doubts adds at least one verdict, so an exam is mastered in
    at most as many attempts as its largest number of options.
    """

    def __init__(self, guesser: Guesser) -> None:
        self._guesser = guesser

    def choose(self, question: ExamQuestion, knowledge: ExamKnowledge) -> Selection:
        known = knowledge.about(question.text)
        correct = tuple(o for o in question.options if o in known.correct)
        unknown = tuple(
            o for o in question.options if o not in known.correct and o not in known.wrong
        )
        if question.kind.is_single_choice:
            if correct:
                return Selection.of(question, correct[:1])
            return Selection.of(
                question, self._guesser.pick(question.kind, unknown or question.options)
            )
        if unknown:
            guess = self._guesser.pick(question.kind, unknown)
            return Selection.of(question, (*correct, *guess))
        if correct:
            return Selection.of(question, correct)
        return Selection.of(question, self._guesser.pick(question.kind, question.options))
