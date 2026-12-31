import pytest

from exam_bot.domain import (
    Attempt,
    ExamNumber,
    ExamQuestion,
    Fact,
    GradedQuestion,
    QuestionKind,
    Score,
    Selection,
    Verdict,
)

EXAM = ExamNumber(1)
Q1 = ExamQuestion("Q1", QuestionKind.RADIO, ("a", "b", "c"))
Q2 = ExamQuestion("Q2", QuestionKind.CHECK, ("x", "y", "z"))


def started() -> Attempt:
    return Attempt.start(EXAM, number=1, questions_total=2)


def answered() -> Attempt:
    attempt = started()
    attempt.answer(Q1, Selection.of(Q1, ["a"]))
    attempt.answer(Q2, Selection.of(Q2, ["x"]))
    return attempt


def test_score_is_a_ratio_with_a_perfect_flag() -> None:
    assert Score(2, 5).percent == 40
    assert Score(5, 5).is_perfect
    assert not Score(4, 5).is_perfect


def test_a_question_can_be_answered_only_once() -> None:
    attempt = started()
    attempt.answer(Q1, Selection.of(Q1, ["a"]))

    with pytest.raises(ValueError, match="already answered"):
        attempt.answer(Q1, Selection.of(Q1, ["b"]))


def test_grading_needs_every_question_answered() -> None:
    attempt = started()
    attempt.answer(Q1, Selection.of(Q1, ["a"]))

    with pytest.raises(ValueError, match="2 questions"):
        attempt.grade([])


def test_grading_scores_the_attempt() -> None:
    graded = [
        GradedQuestion("Q1", (Verdict("a", is_correct=True),), is_correct=True),
        GradedQuestion("Q2", (Verdict("x", is_correct=True),), is_correct=False),
    ]

    event = answered().grade(graded)

    assert event.score == Score(1, 2)
    assert event.attempt_number == 1


def test_a_graded_attempt_is_closed() -> None:
    attempt = answered()
    graded = [
        GradedQuestion("Q1", (Verdict("a", is_correct=True),), is_correct=True),
        GradedQuestion("Q2", (Verdict("x", is_correct=True),), is_correct=False),
    ]
    attempt.grade(graded)

    with pytest.raises(ValueError, match="already graded"):
        attempt.grade(graded)
    with pytest.raises(ValueError, match="already graded"):
        attempt.answer(Q2, Selection.of(Q2, ["y"]))


def test_the_event_carries_what_each_selected_option_taught_us() -> None:
    graded = [
        GradedQuestion("Q1", (Verdict("a", is_correct=False),), is_correct=False),
        GradedQuestion("Q2", (Verdict("x", is_correct=True),), is_correct=False),
    ]

    event = answered().grade(graded)

    assert Fact("Q1", QuestionKind.RADIO, "a", is_correct=False) in event.facts
    assert Fact("Q2", QuestionKind.CHECK, "x", is_correct=True) in event.facts


def test_a_fully_correct_question_also_teaches_that_the_unselected_options_are_wrong() -> None:
    graded = [
        GradedQuestion("Q1", (Verdict("a", is_correct=True),), is_correct=True),
        GradedQuestion("Q2", (Verdict("x", is_correct=False),), is_correct=False),
    ]

    event = answered().grade(graded)

    assert Fact("Q1", QuestionKind.RADIO, "b", is_correct=False) in event.facts
    assert Fact("Q1", QuestionKind.RADIO, "c", is_correct=False) in event.facts
    assert not any(f.question == "Q2" and f.option in {"y", "z"} for f in event.facts)
