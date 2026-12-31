"""DynamoDB-specific behaviour: pagination, construction and number handling."""

from collections.abc import Callable, Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from exam_api.adapters.dynamodb import DynamoDbAnswerStore
from exam_api.domain.answer import AnswerCriteria, AnswerRecord, TextMatch

Make = Callable[..., AnswerRecord]


@pytest.fixture
def scan_spy(dynamodb_table: Any) -> Iterator[MagicMock]:
    """Counts the pages a scan walks while still hitting the fake table."""
    with patch.object(dynamodb_table, "scan", wraps=dynamodb_table.scan) as spy:
        yield spy


def test_list_all_follows_every_page(
    dynamodb_table: Any, scan_spy: MagicMock, make_answer: Make
) -> None:
    store = DynamoDbAnswerStore(dynamodb_table, page_size=2)
    store.put_many(make_answer(answer_text=f"a{n}") for n in range(7))
    assert len(store.list_all()) == 7
    assert scan_spy.call_count > 1


def test_search_follows_every_page_and_filters_after_each(
    dynamodb_table: Any, scan_spy: MagicMock, make_answer: Make
) -> None:
    store = DynamoDbAnswerStore(dynamodb_table, page_size=2)
    store.put_many(make_answer(answer_text=f"a{n}", is_correct=n % 3 == 0) for n in range(9))
    found = store.search(AnswerCriteria(is_correct=True), TextMatch.BEGINS_WITH)
    assert len(found) == 3
    assert scan_spy.call_count > 1


def test_unpaged_store_reads_everything_in_one_go(
    dynamodb_table: Any, scan_spy: MagicMock, make_answer: Make
) -> None:
    store = DynamoDbAnswerStore(dynamodb_table)
    store.put_many(make_answer(answer_text=f"a{n}") for n in range(7))
    assert len(store.list_all()) == 7
    assert scan_spy.call_count == 1


def test_exam_number_comes_back_as_an_int(dynamodb_table: Any, make_answer: Make) -> None:
    store = DynamoDbAnswerStore(dynamodb_table)
    store.put(make_answer(exam_number=12))
    listed = store.list_all()
    assert listed[0].exam_number == 12
    assert type(listed[0].exam_number) is int


def test_from_table_name_builds_the_resource_lazily(dynamodb_table: Any, make_answer: Make) -> None:
    store = DynamoDbAnswerStore.from_table_name(dynamodb_table.name)
    store.put(make_answer())
    assert store.get("q1", "Paris") == make_answer()
