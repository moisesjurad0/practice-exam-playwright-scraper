"""The contract suites applied to the adapters that need no browser and no server."""

from pathlib import Path

import pytest

from exam_bot.adapters.file_store import JsonFileAnswerStore
from exam_bot.adapters.memory_store import InMemoryAnswerStore
from exam_bot.adapters.simulated_site import SimQuestion, SimulatedSite
from exam_bot.application.ports import AnswerStore, ExamSite
from exam_bot.domain import (
    AnsweringPolicy,
    ExamNumber,
    FirstOptionGuesser,
    GuessOnly,
    KnowledgeFirst,
    QuestionKind,
    SeededRandomGuesser,
)
from exam_bot.testing.contracts import (
    AnsweringPolicyContract,
    AnswerStoreContract,
    ExamSiteContract,
)


class TestSimulatedSite(ExamSiteContract):
    def make_site(self) -> tuple[ExamSite, ExamNumber]:
        questions = [
            SimQuestion("Q1", QuestionKind.RADIO, ("a", "b"), frozenset({"b"})),
            SimQuestion("Q2", QuestionKind.CHECK, ("x", "y", "z"), frozenset({"x", "y"})),
        ]
        return SimulatedSite({ExamNumber(1): questions}), ExamNumber(1)


class TestInMemoryAnswerStore(AnswerStoreContract):
    def make_store(self) -> AnswerStore:
        return InMemoryAnswerStore()


class TestJsonFileAnswerStore(AnswerStoreContract):
    @pytest.fixture(autouse=True)
    def _directory(self, tmp_path: Path) -> None:
        self.directory = tmp_path

    def make_store(self) -> AnswerStore:
        return JsonFileAnswerStore(self.directory / "answers.json")


class TestKnowledgeFirstPolicy(AnsweringPolicyContract):
    def make_policy(self) -> AnsweringPolicy:
        return KnowledgeFirst(SeededRandomGuesser(1))


class TestGuessOnlyPolicy(AnsweringPolicyContract):
    def make_policy(self) -> AnsweringPolicy:
        return GuessOnly(FirstOptionGuesser())
