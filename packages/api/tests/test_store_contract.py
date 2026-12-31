"""What every store adapter must do, run against memory and DynamoDB (moto)."""

from collections.abc import Callable

from exam_api.composition import AnswerStore
from exam_api.domain.answer import AnswerCriteria, AnswerRecord, TextMatch

Make = Callable[..., AnswerRecord]


def keys(records: list[AnswerRecord]) -> list[tuple[str, str]]:
    return sorted((r.id, r.answer_text) for r in records)


def test_put_then_get_returns_the_record(store: AnswerStore, make_answer: Make) -> None:
    record = make_answer()
    store.put(record)
    assert store.get("q1", "Paris") == record


def test_get_of_an_unknown_key_is_none(store: AnswerStore) -> None:
    assert store.get("nope", "nothing") is None


def test_put_with_the_same_key_overwrites(store: AnswerStore, make_answer: Make) -> None:
    store.put(make_answer(is_correct=True))
    store.put(make_answer(is_correct=False))
    got = store.get("q1", "Paris")
    assert got is not None
    assert got.is_correct is False
    assert len(store.list_all()) == 1


def test_values_keep_their_types(store: AnswerStore, make_answer: Make) -> None:
    store.put(make_answer(exam_number=7, is_correct=False))
    got = store.get("q1", "Paris")
    assert got is not None
    assert got.exam_number == 7
    assert type(got.exam_number) is int
    assert got.is_correct is False


def test_put_many_writes_more_than_one_batch(store: AnswerStore, make_answer: Make) -> None:
    store.put_many([make_answer(answer_text=f"a{n}") for n in range(60)])
    assert len(store.list_all()) == 60


def test_put_many_of_nothing_is_fine(store: AnswerStore) -> None:
    store.put_many([])
    assert store.list_all() == []


def test_delete_removes_only_that_record(store: AnswerStore, seeded: list[AnswerRecord]) -> None:
    store.delete("q1", "Paris")
    assert ("q1", "Paris") not in keys(store.list_all())
    assert len(store.list_all()) == len(seeded) - 1


def test_delete_of_an_unknown_key_is_silent(store: AnswerStore, seeded: list[AnswerRecord]) -> None:
    store.delete("q9", "none")
    assert len(store.list_all()) == len(seeded)


def test_search_with_no_criteria_returns_everything(
    store: AnswerStore, seeded: list[AnswerRecord]
) -> None:
    for mode in TextMatch:
        assert keys(store.search(AnswerCriteria(), mode)) == keys(seeded)


def test_search_prefix_on_the_key_fields(store: AnswerStore, seeded: list[AnswerRecord]) -> None:
    found = store.search(AnswerCriteria(answer_text="Par"), TextMatch.BEGINS_WITH)
    assert keys(found) == [("q1", "Paris"), ("q1", "Parma"), ("q2", "Paris is in France")]
    found = store.search(AnswerCriteria(id="q2"), TextMatch.CONTAINS)
    assert keys(found) == [("q2", "Paris is in France"), ("q2", "Rome")]


def test_search_exact_fields_and_the_false_flag(
    store: AnswerStore, seeded: list[AnswerRecord]
) -> None:
    criteria = AnswerCriteria(question_type="CHECK", exam_number=2, is_correct=False)
    assert keys(store.search(criteria, TextMatch.CONTAINS)) == [("q2", "Rome")]
    found = store.search(AnswerCriteria(is_correct=False), TextMatch.BEGINS_WITH)
    assert keys(found) == [("q1", "Lyon"), ("q1", "Parma"), ("q2", "Rome")]


def test_search_last_modified_follows_the_mode(
    store: AnswerStore, seeded: list[AnswerRecord]
) -> None:
    criteria = AnswerCriteria(last_modified="01-01T")
    assert len(store.search(criteria, TextMatch.CONTAINS)) == len(seeded)
    assert store.search(criteria, TextMatch.BEGINS_WITH) == []


def test_query_exact_by_the_full_key(store: AnswerStore, seeded: list[AnswerRecord]) -> None:
    found = store.query_exact("q1", "Paris", AnswerCriteria())
    assert keys(found) == [("q1", "Paris")]
    assert store.query_exact("q1", "Pari", AnswerCriteria()) == []


def test_query_exact_applies_the_extra_filters(
    store: AnswerStore, seeded: list[AnswerRecord]
) -> None:
    hit = store.query_exact("q1", "Parma", AnswerCriteria(is_correct=False))
    assert keys(hit) == [("q1", "Parma")]
    assert store.query_exact("q1", "Parma", AnswerCriteria(is_correct=True)) == []
    assert store.query_exact("q1", "Parma", AnswerCriteria(last_modified="2024-01")) == []


def test_query_exact_ignores_key_fields_inside_the_criteria(
    store: AnswerStore, seeded: list[AnswerRecord]
) -> None:
    found = store.query_exact("q1", "Paris", AnswerCriteria(id="other", answer_text="other"))
    assert keys(found) == [("q1", "Paris")]
