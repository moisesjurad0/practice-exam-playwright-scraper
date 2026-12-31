import pytest

from exam_bot.domain import (
    ExamKnowledge,
    ExamNumber,
    ExamQuestion,
    Fact,
    FirstOptionGuesser,
    GuessOnly,
    KnowledgeFirst,
    QuestionKind,
    SeededRandomGuesser,
)

RADIO = ExamQuestion("R", QuestionKind.RADIO, ("a", "b", "c"))
CHECK = ExamQuestion("C", QuestionKind.CHECK, ("x", "y", "z"))


def knowledge(*facts: Fact) -> ExamKnowledge:
    k = ExamKnowledge(ExamNumber(1))
    k.learn(facts)
    return k


def f(q: ExamQuestion, option: str, *, correct: bool) -> Fact:
    return Fact(q.text, q.kind, option, is_correct=correct)


def test_an_unknown_question_is_guessed() -> None:
    policy = KnowledgeFirst(FirstOptionGuesser())

    assert policy.choose(RADIO, knowledge()).options == ("a",)


def test_a_known_correct_answer_is_used() -> None:
    k = knowledge(f(RADIO, "b", correct=True))

    assert KnowledgeFirst(FirstOptionGuesser()).choose(RADIO, k).options == ("b",)


def test_options_known_wrong_are_eliminated_before_guessing() -> None:
    k = knowledge(f(RADIO, "a", correct=False), f(RADIO, "b", correct=False))

    assert KnowledgeFirst(FirstOptionGuesser()).choose(RADIO, k).options == ("c",)


def test_a_multiple_choice_keeps_what_is_known_and_adds_a_guess_from_the_unknown() -> None:
    k = knowledge(f(CHECK, "x", correct=True), f(CHECK, "y", correct=False))

    assert KnowledgeFirst(FirstOptionGuesser()).choose(CHECK, k).options == ("x", "z")


def test_a_fully_classified_multiple_choice_answers_exactly_the_correct_options() -> None:
    k = knowledge(
        f(CHECK, "x", correct=True), f(CHECK, "y", correct=True), f(CHECK, "z", correct=False)
    )

    assert KnowledgeFirst(FirstOptionGuesser()).choose(CHECK, k).options == ("x", "y")


def test_when_everything_is_known_wrong_it_guesses_again_instead_of_failing() -> None:
    # The site must have changed: do not crash, start over.
    k = knowledge(*(f(RADIO, o, correct=False) for o in RADIO.options))

    assert KnowledgeFirst(FirstOptionGuesser()).choose(RADIO, k).options == ("a",)


def test_guess_only_ignores_what_is_known() -> None:
    k = knowledge(f(RADIO, "b", correct=True))

    assert GuessOnly(FirstOptionGuesser()).choose(RADIO, k).options == ("a",)


def test_the_seeded_random_guesser_is_repeatable() -> None:
    first = [SeededRandomGuesser(7).pick(CHECK.kind, ("x", "y", "z")) for _ in range(3)]
    second = [SeededRandomGuesser(7).pick(CHECK.kind, ("x", "y", "z")) for _ in range(3)]

    assert first == second


@pytest.mark.parametrize("seed", range(20))
def test_the_random_guesser_never_returns_an_empty_or_foreign_guess(seed: int) -> None:
    guesser = SeededRandomGuesser(seed)
    picked = guesser.pick(QuestionKind.CHECK, ("x", "y", "z"))

    assert picked
    assert set(picked) <= {"x", "y", "z"}
    assert len(guesser.pick(QuestionKind.RADIO, ("x", "y", "z"))) == 1
