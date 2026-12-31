import pytest

from exam_bot.adapters.memory_store import InMemoryAnswerStore
from exam_bot.adapters.simulated_site import SimQuestion, SimulatedSite
from exam_bot.application import LearnExam
from exam_bot.application.ports import ExamNotFoundError
from exam_bot.domain import (
    ExamNumber,
    FirstOptionGuesser,
    GuessOnly,
    KnowledgeFirst,
    QuestionKind,
    SeededRandomGuesser,
)

EXAM = ExamNumber(1)

QUESTIONS = [
    SimQuestion("Q1 single", QuestionKind.RADIO, ("a", "b", "c"), frozenset({"b"})),
    SimQuestion("Q2 multiple", QuestionKind.CHECK, ("x", "y", "z"), frozenset({"x", "y"})),
    SimQuestion("Q3 boolean", QuestionKind.RADIO_BOOL, ("True", "False"), frozenset({"False"})),
    SimQuestion("Q4 single", QuestionKind.RADIO, ("p", "q", "r"), frozenset({"r"})),
    SimQuestion("Q5 lucky", QuestionKind.RADIO, ("m", "n"), frozenset({"m"})),
]
MAX_OPTIONS = 3


def site() -> SimulatedSite:
    return SimulatedSite({EXAM: QUESTIONS})


def learner(
    store: InMemoryAnswerStore, *, seed: int | None = None, attempts: int = MAX_OPTIONS
) -> LearnExam:
    guesser = FirstOptionGuesser() if seed is None else SeededRandomGuesser(seed)
    return LearnExam(site(), store, KnowledgeFirst(guesser), max_attempts=attempts)


def test_the_second_attempt_scores_higher_than_the_first() -> None:
    report = learner(InMemoryAnswerStore()).__call__(EXAM)

    first, second = report.attempts[0], report.attempts[1]
    assert second.score.correct > first.score.correct


def test_with_deterministic_guessing_the_exam_is_mastered_by_the_third_attempt() -> None:
    report = learner(InMemoryAnswerStore())(EXAM)

    assert [a.score.correct for a in report.attempts] == [1, 4, 5]
    assert report.mastered
    assert report.final_score.percent == 100


@pytest.mark.parametrize("seed", range(25))
def test_any_guesser_masters_the_exam_within_as_many_attempts_as_the_largest_question_has_options(
    seed: int,
) -> None:
    report = learner(InMemoryAnswerStore(), seed=seed)(EXAM)

    assert report.mastered
    assert len(report.attempts) <= MAX_OPTIONS


def test_it_stops_as_soon_as_the_score_is_perfect() -> None:
    report = learner(InMemoryAnswerStore(), attempts=10)(EXAM)

    assert len(report.attempts) == 3


def test_it_stops_at_the_attempt_limit_when_not_perfect() -> None:
    report = learner(InMemoryAnswerStore(), attempts=1)(EXAM)

    assert len(report.attempts) == 1
    assert not report.mastered


def test_each_attempt_stores_only_what_is_new() -> None:
    store = InMemoryAnswerStore()

    report = learner(store)(EXAM)

    assert [a.new_facts for a in report.attempts] == [6, 6, 1]
    assert store.saves == 3
    assert len(store.facts_of(EXAM)) == 13  # every option of the exam, once


def test_running_again_on_a_learned_exam_is_perfect_at_once_and_stores_nothing() -> None:
    store = InMemoryAnswerStore()
    learner(store)(EXAM)
    saves_before = store.saves

    report = learner(store)(EXAM)

    assert len(report.attempts) == 1
    assert report.attempts[0].score.percent == 100
    assert report.attempts[0].new_facts == 0
    assert store.saves == saves_before


def test_guess_only_never_improves_because_it_does_not_learn() -> None:
    store = InMemoryAnswerStore()
    use_case = LearnExam(site(), store, GuessOnly(FirstOptionGuesser()), max_attempts=3)

    report = use_case(EXAM)

    assert {a.score.correct for a in report.attempts} == {1}
    assert not report.mastered


def test_an_unknown_exam_is_reported() -> None:
    with pytest.raises(ExamNotFoundError, match="99"):
        learner(InMemoryAnswerStore())(ExamNumber(99))


def test_an_attempt_limit_below_one_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one attempt"):
        LearnExam(
            site(), InMemoryAnswerStore(), KnowledgeFirst(FirstOptionGuesser()), max_attempts=0
        )
