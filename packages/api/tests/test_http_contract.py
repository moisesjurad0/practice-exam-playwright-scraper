"""The HTTP wire contract, run against the memory store and DynamoDB (moto).

The first block ports the 31 behaviours pinned by the original API; the block
after it covers what was added when the API was rebuilt.
"""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from exam_api.adapters.dynamodb import DynamoDbAnswerStore
from exam_api.adapters.http.app import build_app
from exam_api.application.read.handlers import QueryHandlers
from exam_api.application.write.handlers import CommandHandlers
from exam_api.composition import AnswerStore
from exam_api.domain.answer import AnswerRecord

BASE = "/api/v1/questions"
Item = dict[str, Any]
MakeItem = Callable[..., Item]


def app_over(store: AnswerStore, **options: Any) -> TestClient:
    return TestClient(build_app(CommandHandlers(store), QueryHandlers(store), **options))


@pytest.fixture
def client(store: AnswerStore) -> TestClient:
    return app_over(store)


def keys(response: Response) -> list[tuple[str, str]]:
    """(id, answer_text) pairs of the items in a scan or query response."""
    return sorted((i["id"], i["answer_text"]) for i in response.json()["Items"])

    # === behaviours of the original API =========================================

    """(id, answer_text) pairs of the items in a scan or query response."""
    return sorted((i["id"], i["answer_text"]) for i in response.json()["Items"])


# --- health routes ---------------------------------------------------------


def test_ok_routes_return_ok(client: TestClient) -> None:
    for path in ("/ok", "/test"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == "ok"


# --- PUT / and GET /{id}/{answer_text} ------------------------------------


def test_put_then_get_returns_the_item(client: TestClient, make_item: MakeItem) -> None:
    item = make_item()
    put = client.put(f"{BASE}/", json=item)
    assert put.status_code == 200
    assert put.json()["ResponseMetadata"]["HTTPStatusCode"] == 200

    got = client.get(f"{BASE}/q1/Paris")
    assert got.status_code == 200
    assert got.json()["Items"] == [item]
    assert got.json()["Count"] == 1


def test_put_same_key_overwrites_the_item(client: TestClient, make_item: MakeItem) -> None:
    client.put(f"{BASE}/", json=make_item(is_correct=True))
    client.put(f"{BASE}/", json=make_item(is_correct=False))

    items = client.get(f"{BASE}/q1/Paris").json()["Items"]
    assert len(items) == 1
    assert items[0]["is_correct"] is False


def test_get_unknown_key_is_200_with_no_items(client: TestClient) -> None:
    response = client.get(f"{BASE}/nope/nothing")
    assert response.status_code == 200
    assert response.json()["Items"] == []
    assert response.json()["Count"] == 0


def test_get_decodes_spaces_in_answer_text(client: TestClient, make_item: MakeItem) -> None:
    item = make_item(answer_text="Paris is in France")
    client.put(f"{BASE}/", json=item)
    got = client.get(f"{BASE}/q1/Paris%20is%20in%20France")
    assert got.json()["Items"] == [item]


# --- GET / (scan) ----------------------------------------------------------


def test_get_all_on_an_empty_table(client: TestClient) -> None:
    response = client.get(f"{BASE}/")
    assert response.status_code == 200
    assert response.json()["Items"] == []


def test_get_all_returns_every_item(client: TestClient, seeded: list[AnswerRecord]) -> None:
    response = client.get(f"{BASE}/")
    assert response.status_code == 200
    assert response.json()["Count"] == len(seeded)
    assert keys(response) == sorted((i.id, i.answer_text) for i in seeded)


# --- PUT /batch ------------------------------------------------------------


def test_batch_put_writes_all_items(client: TestClient, make_item: MakeItem) -> None:
    items = [make_item(answer_text=f"a{n}") for n in range(30)]  # > 25 per request
    response = client.put(f"{BASE}/batch", json=items)
    assert response.status_code == 200
    assert response.json() == {"message": "Items updated successfully"}
    assert client.get(f"{BASE}/").json()["Count"] == 30


def test_batch_put_empty_list_is_accepted(client: TestClient) -> None:
    response = client.put(f"{BASE}/batch", json=[])
    assert response.status_code == 200
    assert client.get(f"{BASE}/").json()["Count"] == 0


# --- DELETE ----------------------------------------------------------------


def test_delete_removes_only_that_item(client: TestClient, seeded: list[AnswerRecord]) -> None:
    response = client.delete(f"{BASE}/q1/Paris")
    assert response.status_code == 200
    remaining = keys(client.get(f"{BASE}/"))
    assert ("q1", "Paris") not in remaining
    assert len(remaining) == len(seeded) - 1


def test_delete_unknown_key_is_still_200(client: TestClient, seeded: list[AnswerRecord]) -> None:
    response = client.delete(f"{BASE}/q9/none")
    assert response.status_code == 200
    assert client.get(f"{BASE}/").json()["Count"] == len(seeded)


# --- validation ------------------------------------------------------------


def test_put_missing_field_is_422(client: TestClient, make_item: MakeItem) -> None:
    item = make_item()
    del item["answer_text"]
    response = client.put(f"{BASE}/", json=item)
    assert response.status_code == 422
    assert client.get(f"{BASE}/").json()["Count"] == 0


def test_put_wrong_type_is_422(client: TestClient, make_item: MakeItem) -> None:
    response = client.put(f"{BASE}/", json=make_item(exam_number="not a number"))
    assert response.status_code == 422


def test_put_empty_body_is_422(client: TestClient) -> None:
    assert client.put(f"{BASE}/", json={}).status_code == 422


def test_batch_with_one_invalid_item_writes_nothing(
    client: TestClient, make_item: MakeItem
) -> None:
    bad = make_item(answer_text="bad")
    del bad["id"]
    response = client.put(f"{BASE}/batch", json=[make_item(), bad])
    assert response.status_code == 422
    assert client.get(f"{BASE}/").json()["Count"] == 0


def test_batch_body_must_be_a_list(client: TestClient, make_item: MakeItem) -> None:
    assert client.put(f"{BASE}/batch", json=make_item()).status_code == 422


def test_question_type_is_not_restricted_to_the_enum(
    client: TestClient, make_item: MakeItem
) -> None:
    """The model types question_type as str, so any text is stored."""
    response = client.put(f"{BASE}/", json=make_item(question_type="ANYTHING"))
    assert response.status_code == 200


def test_search_rejects_wrong_types(client: TestClient) -> None:
    response = client.post(f"{BASE}/search/contains", json={"exam_number": "x"})
    assert response.status_code == 422


def test_query_eq_requires_id_and_answer_text(client: TestClient) -> None:
    assert client.post(f"{BASE}/search/query_eq", json={"id": "q1"}).status_code == 422
    assert client.post(f"{BASE}/search/query_eq", json={"answer_text": "Paris"}).status_code == 422


# --- search/begins_with ----------------------------------------------------


def test_begins_with_empty_body_returns_everything(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(f"{BASE}/search/begins_with", json={})
    assert response.status_code == 200
    assert response.json()["Count"] == len(seeded)


def test_begins_with_answer_text_prefix(client: TestClient, seeded: list[AnswerRecord]) -> None:
    response = client.post(f"{BASE}/search/begins_with", json={"answer_text": "Par"})
    assert response.status_code == 200
    assert keys(response) == [
        ("q1", "Paris"),
        ("q1", "Parma"),
        ("q2", "Paris is in France"),
    ]


def test_begins_with_id_prefix(client: TestClient, seeded: list[AnswerRecord]) -> None:
    response = client.post(f"{BASE}/search/begins_with", json={"id": "q2"})
    assert response.status_code == 200
    assert keys(response) == [("q2", "Paris is in France"), ("q2", "Rome")]


def test_begins_with_combines_filters_with_and(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(
        f"{BASE}/search/begins_with",
        json={"answer_text": "Par", "is_correct": True},
    )
    assert keys(response) == [("q1", "Paris"), ("q2", "Paris is in France")]


def test_begins_with_no_match(client: TestClient, seeded: list[AnswerRecord]) -> None:
    response = client.post(f"{BASE}/search/begins_with", json={"answer_text": "zzz"})
    assert response.status_code == 200
    assert response.json()["Items"] == []


def test_begins_with_matches_last_modified_by_prefix(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(f"{BASE}/search/begins_with", json={"last_modified": "2024-01"})
    assert response.json()["Count"] == len(seeded)


# --- search/contains -------------------------------------------------------


def test_contains_empty_body_returns_everything(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(f"{BASE}/search/contains", json={})
    assert response.json()["Count"] == len(seeded)


def test_contains_exact_filters_on_type_number_and_flag(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(
        f"{BASE}/search/contains",
        json={"question_type": "CHECK", "exam_number": 2, "is_correct": False},
    )
    assert keys(response) == [("q2", "Rome")]


def test_contains_false_flag_is_a_real_filter(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(f"{BASE}/search/contains", json={"is_correct": False})
    assert keys(response) == [("q1", "Lyon"), ("q1", "Parma"), ("q2", "Rome")]


def test_contains_last_modified_substring(client: TestClient, seeded: list[AnswerRecord]) -> None:
    hit = client.post(f"{BASE}/search/contains", json={"last_modified": "01-01T"})
    assert hit.json()["Count"] == len(seeded)
    miss = client.post(f"{BASE}/search/contains", json={"last_modified": "1999"})
    assert miss.json()["Items"] == []


# --- search/query_eq -------------------------------------------------------


def test_query_eq_by_full_key(client: TestClient, seeded: list[AnswerRecord]) -> None:
    response = client.post(f"{BASE}/search/query_eq", json={"id": "q1", "answer_text": "Paris"})
    assert response.status_code == 200
    assert keys(response) == [("q1", "Paris")]


def test_query_eq_filters_on_other_attributes(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    hit = client.post(
        f"{BASE}/search/query_eq",
        json={"id": "q1", "answer_text": "Parma", "is_correct": False},
    )
    assert keys(hit) == [("q1", "Parma")]

    miss = client.post(
        f"{BASE}/search/query_eq",
        json={"id": "q1", "answer_text": "Parma", "is_correct": True},
    )
    assert miss.status_code == 200
    assert miss.json()["Items"] == []


# === added in the rebuild ====================================================


def test_single_put_answers_with_a_write_acknowledgement_only(
    client: TestClient, make_item: MakeItem
) -> None:
    response = client.put(f"{BASE}/", json=make_item())
    assert response.json() == {"ResponseMetadata": {"HTTPStatusCode": 200}}


def test_delete_answers_with_a_write_acknowledgement(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.delete(f"{BASE}/q1/Paris")
    assert response.json() == {"ResponseMetadata": {"HTTPStatusCode": 200}}


def test_responses_have_exactly_the_documented_fields(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    body = client.get(f"{BASE}/").json()
    assert set(body) == {"Items", "Count"}
    assert set(body["Items"][0]) == {
        "id",
        "answer_text",
        "exam_number",
        "question_type",
        "is_correct",
        "last_modified",
    }


def test_query_eq_with_only_the_key_fields_works(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(f"{BASE}/search/query_eq", json={"id": "q2", "answer_text": "Rome"})
    assert response.status_code == 200
    assert keys(response) == [("q2", "Rome")]
    assert response.json()["Count"] == 1


def test_query_eq_with_several_filters_needs_all_of_them(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    body = {"id": "q2", "answer_text": "Rome", "question_type": "CHECK", "exam_number": 2}
    assert keys(client.post(f"{BASE}/search/query_eq", json=body)) == [("q2", "Rome")]
    body["exam_number"] = 3
    assert client.post(f"{BASE}/search/query_eq", json=body).json()["Items"] == []


def test_query_eq_never_does_prefix_matching(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(f"{BASE}/search/query_eq", json={"id": "q1", "answer_text": "Par"})
    assert response.json()["Items"] == []


def test_contains_treats_answer_text_as_a_prefix_filter(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    """Quirk kept from the original API: only last_modified is a substring there."""
    response = client.post(f"{BASE}/search/contains", json={"answer_text": "France"})
    assert response.json()["Items"] == []
    response = client.post(f"{BASE}/search/contains", json={"answer_text": "Paris"})
    assert keys(response) == [("q1", "Paris"), ("q2", "Paris is in France")]


def test_a_search_with_unknown_fields_ignores_them(
    client: TestClient, seeded: list[AnswerRecord]
) -> None:
    response = client.post(f"{BASE}/search/begins_with", json={"nonsense": 1})
    assert response.json()["Count"] == len(seeded)


def test_unknown_route_is_404(client: TestClient) -> None:
    assert client.get("/nowhere").status_code == 404


def test_openapi_document_lists_the_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    assert f"{BASE}/search/query_eq" in paths
    assert f"{BASE}/batch" in paths


def test_list_walks_every_page_of_a_paged_dynamodb_store(
    dynamodb_table: Any, make_item: MakeItem
) -> None:
    """The original API returned only the first page of a scan."""
    client = app_over(DynamoDbAnswerStore(dynamodb_table, page_size=2))
    client.put(f"{BASE}/batch", json=[make_item(answer_text=f"a{n}") for n in range(9)])
    assert client.get(f"{BASE}/").json()["Count"] == 9
    found = client.post(f"{BASE}/search/begins_with", json={"answer_text": "a"})
    assert found.json()["Count"] == 9


# --- CORS: nothing is allowed unless configured ------------------------------


def test_cors_is_closed_by_default(store: AnswerStore) -> None:
    client = app_over(store)
    response = client.get("/ok", headers={"Origin": "https://example.org"})
    assert "access-control-allow-origin" not in response.headers


def test_cors_allows_only_the_configured_origins(store: AnswerStore) -> None:
    client = app_over(store, cors_origins=("https://example.org",))
    allowed = client.get("/ok", headers={"Origin": "https://example.org"})
    assert allowed.headers["access-control-allow-origin"] == "https://example.org"
    other = client.get("/ok", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in other.headers
