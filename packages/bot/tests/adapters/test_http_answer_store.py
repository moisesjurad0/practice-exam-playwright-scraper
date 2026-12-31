import json

import httpx
import pytest

from exam_bot.adapters.http_store import HttpAnswerStore, StoreError
from exam_bot.domain import ExamNumber, Fact, QuestionKind

EXAM = ExamNumber(1)
STAMP = "2026-01-01T00:00:00+00:00"
BASE = "https://api.example.test/Prod/"


def store(handler: httpx.MockTransport, api_key: str | None = None) -> HttpAnswerStore:
    return HttpAnswerStore(
        BASE, api_key=api_key, client=httpx.Client(transport=handler), clock=lambda: STAMP
    )


def test_save_puts_one_record_per_fact_on_the_batch_route() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"message": "Items updated successfully"})

    store(httpx.MockTransport(handler), api_key="k").save(
        EXAM, [Fact("Q", QuestionKind.CHECK, "x", is_correct=True)]
    )

    request = seen[0]
    assert request.method == "PUT"
    assert str(request.url) == "https://api.example.test/Prod/api/v1/questions/batch"
    assert json.loads(request.content) == [
        {
            "id": "Q",
            "exam_number": 1,
            "question_type": "CHECK",
            "answer_text": "x",
            "is_correct": True,
            "last_modified": STAMP,
        }
    ]
    assert request.headers["x-api-key"] == "k"


def test_saving_nothing_sends_nothing() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("no request expected")

    store(httpx.MockTransport(handler)).save(EXAM, [])


def test_load_reads_one_exam_with_a_search_and_rebuilds_the_knowledge() -> None:
    seen: list[httpx.Request] = []
    items = [
        {
            "id": "Q",
            "exam_number": 1,
            "question_type": "RADIO",
            "answer_text": "a",
            "is_correct": True,
            "last_modified": STAMP,
        },
        {
            "id": "Q",
            "exam_number": 1,
            "question_type": "RADIO",
            "answer_text": "b",
            "is_correct": False,
            "last_modified": STAMP,
        },
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"Items": items, "Count": 2})

    knowledge = store(httpx.MockTransport(handler)).load(EXAM)

    assert seen[0].method == "POST"
    assert str(seen[0].url) == "https://api.example.test/Prod/api/v1/questions/search/contains"
    assert json.loads(seen[0].content) == {"exam_number": 1}
    assert knowledge.about("Q").correct == {"a"}
    assert knowledge.about("Q").wrong == {"b"}


def test_http_errors_become_store_errors() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(500, text="boom"))

    with pytest.raises(StoreError, match="500"):
        store(transport).load(EXAM)


def test_a_network_failure_becomes_a_store_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    with pytest.raises(StoreError, match="no route"):
        store(httpx.MockTransport(handler)).save(
            EXAM, [Fact("Q", QuestionKind.RADIO, "a", is_correct=True)]
        )
