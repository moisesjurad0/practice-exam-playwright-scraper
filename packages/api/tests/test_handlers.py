"""Command and query handlers, exercised against the in-memory adapter."""

from collections.abc import Callable

import pytest

from exam_api.adapters.memory import InMemoryAnswerStore
from exam_api.application.read.handlers import QueryHandlers
from exam_api.application.read.queries import (
    GetAnswer,
    ListAnswers,
    SearchBeginsWith,
    SearchContains,
    SearchExact,
)
from exam_api.application.write.commands import DeleteAnswer, PutAnswer, PutAnswers
from exam_api.application.write.handlers import CommandHandlers
from exam_api.domain.answer import AnswerCriteria, AnswerRecord

Make = Callable[..., AnswerRecord]


@pytest.fixture
def memory() -> InMemoryAnswerStore:
    return InMemoryAnswerStore()


@pytest.fixture
def commands(memory: InMemoryAnswerStore) -> CommandHandlers:
    return CommandHandlers(memory)


@pytest.fixture
def queries(memory: InMemoryAnswerStore) -> QueryHandlers:
    return QueryHandlers(memory)


def test_put_answer_writes_through_the_writer_port(
    commands: CommandHandlers, memory: InMemoryAnswerStore, make_answer: Make
) -> None:
    record = make_answer()
    commands.put_answer(PutAnswer(record))
    assert memory.get("q1", "Paris") == record


def test_put_answers_writes_the_whole_batch(
    commands: CommandHandlers, queries: QueryHandlers, make_answer: Make
) -> None:
    batch = tuple(make_answer(answer_text=f"a{n}") for n in range(3))
    commands.put_answers(PutAnswers(batch))
    assert len(queries.list_answers(ListAnswers())) == 3


def test_delete_answer_removes_the_record(
    commands: CommandHandlers, queries: QueryHandlers, make_answer: Make
) -> None:
    commands.put_answer(PutAnswer(make_answer()))
    commands.delete_answer(DeleteAnswer("q1", "Paris"))
    assert queries.get_answer(GetAnswer("q1", "Paris")) is None


def test_get_answer_returns_the_record_or_none(
    commands: CommandHandlers, queries: QueryHandlers, make_answer: Make
) -> None:
    record = make_answer()
    commands.put_answer(PutAnswer(record))
    assert queries.get_answer(GetAnswer("q1", "Paris")) == record
    assert queries.get_answer(GetAnswer("q1", "Rome")) is None


def test_search_handlers_use_their_own_text_mode(
    commands: CommandHandlers, queries: QueryHandlers, make_answer: Make
) -> None:
    commands.put_answer(PutAnswer(make_answer(last_modified="2024-01-01T00:00:00")))
    criteria = AnswerCriteria(last_modified="01-01T")
    assert queries.search_contains(SearchContains(criteria)) != []
    assert queries.search_begins_with(SearchBeginsWith(criteria)) == []


def test_search_exact_handler_takes_the_key_and_extra_filters(
    commands: CommandHandlers, queries: QueryHandlers, make_answer: Make
) -> None:
    commands.put_answer(PutAnswer(make_answer(is_correct=False)))
    hit = queries.search_exact(SearchExact("q1", "Paris", AnswerCriteria(is_correct=False)))
    miss = queries.search_exact(SearchExact("q1", "Paris", AnswerCriteria(is_correct=True)))
    assert len(hit) == 1
    assert miss == []


def test_the_memory_store_hands_out_independent_lists(
    commands: CommandHandlers, queries: QueryHandlers, make_answer: Make
) -> None:
    commands.put_answer(PutAnswer(make_answer()))
    first = queries.list_answers(ListAnswers())
    first.clear()
    assert len(queries.list_answers(ListAnswers())) == 1
