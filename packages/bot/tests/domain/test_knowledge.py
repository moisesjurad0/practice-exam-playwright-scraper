from exam_bot.domain import ExamKnowledge, ExamNumber, Fact, QuestionKind

EXAM = ExamNumber(1)
Q = "Which keyword defines a function?"


def fact(option: str, *, correct: bool, question: str = Q) -> Fact:
    return Fact(question, QuestionKind.RADIO, option, is_correct=correct)


def test_unknown_question_has_no_knowledge() -> None:
    knowledge = ExamKnowledge(EXAM)

    assert knowledge.about(Q).correct == frozenset()
    assert knowledge.about(Q).wrong == frozenset()


def test_learning_a_new_fact_returns_it_as_a_change() -> None:
    knowledge = ExamKnowledge(EXAM)

    changes = knowledge.learn([fact("def", correct=True)])

    assert changes == [fact("def", correct=True)]
    assert knowledge.about(Q).correct == {"def"}


def test_learning_the_same_fact_twice_changes_nothing() -> None:
    knowledge = ExamKnowledge(EXAM)
    knowledge.learn([fact("def", correct=True)])

    assert knowledge.learn([fact("def", correct=True)]) == []


def test_an_option_is_never_both_correct_and_wrong_so_the_latest_verdict_wins() -> None:
    knowledge = ExamKnowledge(EXAM)
    knowledge.learn([fact("def", correct=True)])

    changes = knowledge.learn([fact("def", correct=False)])

    assert changes == [fact("def", correct=False)]
    assert knowledge.about(Q).correct == frozenset()
    assert knowledge.about(Q).wrong == {"def"}


def test_facts_of_different_questions_do_not_mix() -> None:
    knowledge = ExamKnowledge(EXAM)
    knowledge.learn(
        [fact("a", correct=True, question="Q1"), fact("b", correct=False, question="Q2")]
    )

    assert knowledge.about("Q1").correct == {"a"}
    assert knowledge.about("Q2").wrong == {"b"}
    assert knowledge.question_count == 2


def test_all_facts_round_trip() -> None:
    knowledge = ExamKnowledge(EXAM)
    facts = [fact("a", correct=True), fact("b", correct=False)]
    knowledge.learn(facts)

    assert sorted(knowledge.facts(), key=lambda f: f.option) == facts
