"""Contract test suites for the three plug points of the bot.

Subclass the suite that matches your adapter, name the subclass ``Test...`` so pytest collects
it, and override the ``make_*`` hooks. Nothing here imports pytest: plain asserts only.

    class TestMyStore(AnswerStoreContract):
        def make_store(self) -> AnswerStore:
            return MyStore(...)
"""

from exam_bot.application.ports import AnswerStore, ExamNotFoundError, ExamSite
from exam_bot.domain import (
    AnsweringPolicy,
    ExamKnowledge,
    ExamNumber,
    ExamQuestion,
    Fact,
    QuestionKind,
    Selection,
)


class ExamSiteContract:
    """Behaviour every ``ExamSite`` adapter must have."""

    def make_site(self) -> tuple[ExamSite, ExamNumber]:
        """A site and the number of an exam it has (with at least two questions)."""
        raise NotImplementedError

    def unknown_exam(self) -> ExamNumber:
        """A number the site has no exam for."""
        return ExamNumber(9999)

    def test_questions_are_presented_with_unique_options(self) -> None:
        site, exam = self.make_site()
        with site.open_attempt(exam) as session:
            question = session.next_question()
            assert question is not None
            assert question.text
            assert len(question.options) >= 2
            assert len(set(question.options)) == len(question.options)

    def test_a_whole_attempt_is_graded_one_entry_per_question_in_order(self) -> None:
        site, exam = self.make_site()
        asked: list[ExamQuestion] = []
        with site.open_attempt(exam) as session:
            while (question := session.next_question()) is not None:
                asked.append(question)
                session.answer(Selection.of(question, question.options[:1]))
            assert session.next_question() is None
            graded = session.grade()
        assert len(asked) >= 2
        assert [g.question for g in graded] == [q.text for q in asked]

    def test_verdicts_cover_exactly_the_selected_options(self) -> None:
        site, exam = self.make_site()
        chosen: dict[str, tuple[str, ...]] = {}
        with site.open_attempt(exam) as session:
            while (question := session.next_question()) is not None:
                selection = Selection.of(question, question.options[:1])
                chosen[question.text] = selection.options
                session.answer(selection)
            graded = session.grade()
        for entry in graded:
            assert tuple(v.option for v in entry.verdicts) == chosen[entry.question]

    def test_a_question_marked_correct_has_only_correct_verdicts(self) -> None:
        site, exam = self.make_site()
        with site.open_attempt(exam) as session:
            while (question := session.next_question()) is not None:
                session.answer(Selection.of(question, question.options[:1]))
            graded = session.grade()
        for entry in graded:
            if entry.is_correct:
                assert all(v.is_correct for v in entry.verdicts)

    def test_every_attempt_starts_again_from_the_first_question(self) -> None:
        site, exam = self.make_site()
        firsts = []
        for _ in range(2):
            with site.open_attempt(exam) as session:
                question = session.next_question()
                assert question is not None
                firsts.append(question.text)
        assert firsts[0] == firsts[1]

    def test_an_unknown_exam_is_reported(self) -> None:
        site, _ = self.make_site()
        try:
            with site.open_attempt(self.unknown_exam()):
                pass
        except ExamNotFoundError:
            return
        raise AssertionError("ExamNotFoundError was not raised")


class AnswerStoreContract:
    """Behaviour every ``AnswerStore`` adapter must have."""

    def make_store(self) -> AnswerStore:
        raise NotImplementedError

    @staticmethod
    def fact(option: str, *, correct: bool, question: str = "Q") -> Fact:
        return Fact(question, QuestionKind.CHECK, option, is_correct=correct)

    def test_an_unknown_exam_loads_empty(self) -> None:
        assert self.make_store().load(ExamNumber(1)).question_count == 0

    def test_what_is_saved_can_be_loaded(self) -> None:
        store = self.make_store()
        store.save(ExamNumber(1), [self.fact("a", correct=True), self.fact("b", correct=False)])

        known = store.load(ExamNumber(1)).about("Q")

        assert known.correct == {"a"}
        assert known.wrong == {"b"}

    def test_saving_the_same_facts_twice_is_the_same_as_once(self) -> None:
        store = self.make_store()
        facts = [self.fact("a", correct=True)]
        store.save(ExamNumber(1), facts)
        store.save(ExamNumber(1), facts)

        assert store.load(ExamNumber(1)).facts() == facts

    def test_a_later_verdict_replaces_an_earlier_one(self) -> None:
        store = self.make_store()
        store.save(ExamNumber(1), [self.fact("a", correct=True)])
        store.save(ExamNumber(1), [self.fact("a", correct=False)])

        known = store.load(ExamNumber(1)).about("Q")

        assert known.correct == frozenset()
        assert known.wrong == {"a"}

    def test_exams_are_kept_apart(self) -> None:
        store = self.make_store()
        store.save(ExamNumber(1), [self.fact("a", correct=True)])

        assert store.load(ExamNumber(2)).question_count == 0


class AnsweringPolicyContract:
    """Behaviour every ``AnsweringPolicy`` must have, whatever its strategy."""

    def make_policy(self) -> AnsweringPolicy:
        raise NotImplementedError

    QUESTIONS = (
        ExamQuestion("single", QuestionKind.RADIO, ("a", "b", "c")),
        ExamQuestion("multiple", QuestionKind.CHECK, ("x", "y", "z")),
        ExamQuestion("boolean", QuestionKind.RADIO_BOOL, ("True", "False")),
    )

    def test_it_always_answers_with_valid_options_of_the_question(self) -> None:
        policy = self.make_policy()
        for question in self.QUESTIONS:
            selection = policy.choose(question, ExamKnowledge(ExamNumber(1)))
            assert selection.options
            assert set(selection.options) <= set(question.options)
            if question.kind.is_single_choice:
                assert len(selection.options) == 1

    def test_it_does_not_change_the_knowledge_it_is_given(self) -> None:
        policy = self.make_policy()
        knowledge = ExamKnowledge(ExamNumber(1))
        knowledge.learn([Fact("single", QuestionKind.RADIO, "a", is_correct=False)])
        before = knowledge.facts()

        for question in self.QUESTIONS:
            policy.choose(question, knowledge)

        assert knowledge.facts() == before
