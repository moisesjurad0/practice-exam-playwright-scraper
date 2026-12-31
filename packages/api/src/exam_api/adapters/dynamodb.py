"""DynamoDB store: key = ``id`` (partition) + ``answer_text`` (sort)."""

from collections.abc import Iterable, Sequence
from decimal import Decimal
from functools import reduce
from typing import TYPE_CHECKING, Any, Self

import boto3
from boto3.dynamodb.conditions import Attr, ConditionBase, Key

from exam_api.domain.answer import (
    EXACT_FIELDS,
    PREFIX_FIELDS,
    AnswerCriteria,
    AnswerRecord,
    TextMatch,
)

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table


def to_item(answer: AnswerRecord) -> dict[str, Any]:
    return {
        "id": answer.id,
        "answer_text": answer.answer_text,
        "exam_number": answer.exam_number,
        "question_type": answer.question_type,
        "is_correct": answer.is_correct,
        "last_modified": answer.last_modified,
    }


def from_item(item: dict[str, Any]) -> AnswerRecord:
    exam_number = item["exam_number"]
    return AnswerRecord(
        id=item["id"],
        answer_text=item["answer_text"],
        exam_number=int(exam_number) if isinstance(exam_number, Decimal) else exam_number,
        question_type=item["question_type"],
        is_correct=item["is_correct"],
        last_modified=item["last_modified"],
    )


def _all_of(conditions: Sequence[ConditionBase]) -> ConditionBase:
    return reduce(lambda left, right: left & right, conditions)


def _filter(criteria: AnswerCriteria, mode: TextMatch) -> ConditionBase | None:
    conditions: list[ConditionBase] = []
    for name, wanted in criteria.given().items():
        if name in EXACT_FIELDS:
            conditions.append(Attr(name).eq(wanted))
        elif name in PREFIX_FIELDS or mode is TextMatch.BEGINS_WITH:
            conditions.append(Attr(name).begins_with(str(wanted)))
        else:
            conditions.append(Attr(name).contains(str(wanted)))
    return _all_of(conditions) if conditions else None


class DynamoDbAnswerStore:
    """Implements both ports on one DynamoDB table."""

    def __init__(self, table: Table, page_size: int | None = None) -> None:
        self._table = table
        self._page_size = page_size

    @classmethod
    def from_table_name(cls, table_name: str, page_size: int | None = None) -> Self:
        return cls(boto3.resource("dynamodb").Table(table_name), page_size)

    def put(self, answer: AnswerRecord) -> None:
        self._table.put_item(Item=to_item(answer))

    def put_many(self, answers: Iterable[AnswerRecord]) -> None:
        with self._table.batch_writer() as batch:
            for answer in answers:
                batch.put_item(Item=to_item(answer))

    def delete(self, id: str, answer_text: str) -> None:
        self._table.delete_item(Key={"id": id, "answer_text": answer_text})

    def get(self, id: str, answer_text: str) -> AnswerRecord | None:
        found = self._table.get_item(Key={"id": id, "answer_text": answer_text})
        item = found.get("Item")
        return from_item(item) if item else None

    def list_all(self) -> list[AnswerRecord]:
        return self._scan(None)

    def search(self, criteria: AnswerCriteria, mode: TextMatch) -> list[AnswerRecord]:
        return self._scan(_filter(criteria, mode))

    def _scan(self, condition: ConditionBase | None) -> list[AnswerRecord]:
        """Walk every page: ``Limit`` applies before the filter, so keep following the cursor."""
        args: dict[str, Any] = {}
        if condition is not None:
            args["FilterExpression"] = condition
        if self._page_size is not None:
            args["Limit"] = self._page_size
        records: list[AnswerRecord] = []
        while True:
            page = self._table.scan(**args)
            records.extend(from_item(item) for item in page["Items"])
            cursor = page.get("LastEvaluatedKey")
            if not cursor:
                return records
            args["ExclusiveStartKey"] = cursor

    def query_exact(
        self, id: str, answer_text: str, criteria: AnswerCriteria
    ) -> list[AnswerRecord]:
        key = Key("id").eq(id) & Key("answer_text").eq(answer_text)
        # DynamoDB rejects key attributes in a FilterExpression of a query.
        extra = [Attr(name).eq(wanted) for name, wanted in criteria.without_key().given().items()]
        if extra:
            response = self._table.query(
                KeyConditionExpression=key, FilterExpression=_all_of(extra)
            )
        else:
            response = self._table.query(KeyConditionExpression=key)
        return [from_item(item) for item in response["Items"]]
