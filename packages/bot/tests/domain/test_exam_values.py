import pytest

from exam_bot.domain import ExamNumber, ExamQuestion, QuestionKind, Selection


def question(kind: QuestionKind = QuestionKind.RADIO) -> ExamQuestion:
    return ExamQuestion("Which?", kind, ("a", "b", "c"))


def test_exam_number_must_be_positive() -> None:
    with pytest.raises(ValueError, match="positive"):
        ExamNumber(0)


def test_the_kinds_are_the_three_the_api_stores() -> None:
    assert [k.value for k in QuestionKind] == ["RADIO", "CHECK", "RADIO_BOOL"]


def test_a_selection_must_pick_something() -> None:
    with pytest.raises(ValueError, match="at least one"):
        Selection.of(question(), [])


def test_a_selection_can_only_pick_presented_options() -> None:
    with pytest.raises(ValueError, match="not an option"):
        Selection.of(question(), ["z"])


@pytest.mark.parametrize("kind", [QuestionKind.RADIO, QuestionKind.RADIO_BOOL])
def test_single_choice_questions_take_exactly_one_option(kind: QuestionKind) -> None:
    with pytest.raises(ValueError, match="exactly one"):
        Selection.of(question(kind), ["a", "b"])


def test_a_multiple_choice_selection_may_pick_several_and_keeps_presented_order() -> None:
    selection = Selection.of(question(QuestionKind.CHECK), ["c", "a"])

    assert selection.options == ("a", "c")
