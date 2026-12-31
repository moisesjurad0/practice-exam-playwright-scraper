"""The answer model and the matching rules shared by every adapter."""

from collections.abc import Callable

from exam_api.domain.answer import AnswerCriteria, AnswerRecord, TextMatch, matches, matches_exact

Make = Callable[..., AnswerRecord]


def test_empty_criteria_match_everything(make_answer: Make) -> None:
    assert matches(make_answer(), AnswerCriteria(), TextMatch.BEGINS_WITH)
    assert matches(make_answer(), AnswerCriteria(), TextMatch.CONTAINS)


def test_id_and_answer_text_are_always_prefix_filters(make_answer: Make) -> None:
    record = make_answer(id="question-1", answer_text="the capital")
    for mode in TextMatch:
        assert matches(record, AnswerCriteria(id="question"), mode)
        assert matches(record, AnswerCriteria(answer_text="the"), mode)
        assert not matches(record, AnswerCriteria(answer_text="capital"), mode)


def test_type_number_and_flag_are_exact_filters(make_answer: Make) -> None:
    record = make_answer(question_type="CHECK", exam_number=2, is_correct=False)
    assert matches(record, AnswerCriteria(question_type="CHECK"), TextMatch.CONTAINS)
    assert not matches(record, AnswerCriteria(question_type="CHE"), TextMatch.CONTAINS)
    assert matches(record, AnswerCriteria(exam_number=2), TextMatch.CONTAINS)
    assert matches(record, AnswerCriteria(is_correct=False), TextMatch.CONTAINS)
    assert not matches(record, AnswerCriteria(is_correct=True), TextMatch.CONTAINS)


def test_last_modified_follows_the_text_match_mode(make_answer: Make) -> None:
    record = make_answer(last_modified="2024-01-01T00:00:00")
    criteria = AnswerCriteria(last_modified="01-01T")
    assert matches(record, criteria, TextMatch.CONTAINS)
    assert not matches(record, criteria, TextMatch.BEGINS_WITH)
    assert matches(record, AnswerCriteria(last_modified="2024-01"), TextMatch.BEGINS_WITH)


def test_all_given_criteria_must_hold(make_answer: Make) -> None:
    record = make_answer(answer_text="Paris", is_correct=True)
    assert matches(record, AnswerCriteria(answer_text="Par", is_correct=True), TextMatch.CONTAINS)
    assert not matches(
        record, AnswerCriteria(answer_text="Par", is_correct=False), TextMatch.CONTAINS
    )


def test_exact_matching_compares_every_given_field_for_equality(make_answer: Make) -> None:
    record = make_answer(last_modified="2024-01-01T00:00:00")
    assert matches_exact(record, AnswerCriteria(id="q1", answer_text="Paris"))
    assert not matches_exact(record, AnswerCriteria(id="q1", answer_text="Par"))
    assert matches_exact(record, AnswerCriteria(last_modified="2024-01-01T00:00:00"))
    assert not matches_exact(record, AnswerCriteria(last_modified="2024-01"))
