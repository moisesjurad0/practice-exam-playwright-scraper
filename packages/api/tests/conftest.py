"""Shared fixtures: every adapter-agnostic test runs against both stores.

Nothing here needs an AWS account, credentials or network access: moto
intercepts every boto3 call, and the credentials below are dummy values.
"""

from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING, Any

import boto3
import pytest
from moto import mock_aws

if TYPE_CHECKING:
    from exam_api.composition import AnswerStore

from exam_api.domain.answer import AnswerRecord

TABLE_NAME = "Answers"
Item = dict[str, Any]


@pytest.fixture(autouse=True)
def _aws_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in {
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "AWS_SESSION_TOKEN": "testing",
        "AWS_DEFAULT_REGION": "us-east-1",
        "AWS_EC2_METADATA_DISABLED": "true",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("CORS_ORIGINS", "STORE", "API_TABLE_PYSICAL_ID", "ROOT_PATH"):
        monkeypatch.delenv(name, raising=False)


def _create_table() -> Any:
    """An empty DynamoDB table with the key schema of template.yaml."""
    resource = boto3.resource("dynamodb", region_name="us-east-1")
    return resource.create_table(
        TableName=TABLE_NAME,
        KeySchema=[
            {"AttributeName": "id", "KeyType": "HASH"},
            {"AttributeName": "answer_text", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "id", "AttributeType": "S"},
            {"AttributeName": "answer_text", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )


@pytest.fixture
def create_table() -> Callable[[], Any]:
    return _create_table


@pytest.fixture
def dynamodb_table() -> Iterator[Any]:
    with mock_aws():
        yield _create_table()


@pytest.fixture(params=["memory", "dynamodb"])
def store(request: pytest.FixtureRequest) -> Iterator[AnswerStore]:
    """The same ports behind both adapters."""
    if request.param == "memory":
        from exam_api.adapters.memory import InMemoryAnswerStore

        yield InMemoryAnswerStore()
    else:
        from exam_api.adapters.dynamodb import DynamoDbAnswerStore

        with mock_aws():
            yield DynamoDbAnswerStore(_create_table())


@pytest.fixture
def make_item() -> Callable[..., Item]:
    """Build a wire-shaped answer, overriding any field."""

    def factory(**overrides: Any) -> Item:
        item: Item = {
            "id": "q1",
            "exam_number": 1,
            "question_type": "RADIO",
            "answer_text": "Paris",
            "is_correct": True,
            "last_modified": "2024-01-01T00:00:00",
        }
        item.update(overrides)
        return item

    return factory


@pytest.fixture
def make_answer(make_item: Callable[..., Item]) -> Callable[..., AnswerRecord]:
    def factory(**overrides: Any) -> AnswerRecord:
        return AnswerRecord(**make_item(**overrides))

    return factory


@pytest.fixture
def seed_records(make_answer: Callable[..., AnswerRecord]) -> list[AnswerRecord]:
    """Five answers spread over two questions."""
    return [
        make_answer(id="q1", answer_text="Paris", is_correct=True),
        make_answer(id="q1", answer_text="Parma", is_correct=False),
        make_answer(id="q1", answer_text="Lyon", is_correct=False),
        make_answer(
            id="q2",
            exam_number=2,
            question_type="CHECK",
            answer_text="Paris is in France",
            is_correct=True,
        ),
        make_answer(
            id="q2", exam_number=2, question_type="CHECK", answer_text="Rome", is_correct=False
        ),
    ]


@pytest.fixture
def seeded(store: AnswerStore, seed_records: list[AnswerRecord]) -> list[AnswerRecord]:
    store.put_many(seed_records)
    return seed_records
