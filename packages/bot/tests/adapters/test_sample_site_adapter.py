"""The sample site is one configuration of the connector (``sample_site/site.toml``).

These tests need a browser (CI installs Chromium; locally set EXAM_BOT_BROWSER_CHANNEL=chrome).
"""

import pytest

from exam_bot.adapters.configured_site import ConfiguredSiteAdapter
from exam_bot.application.ports import ExamSite
from exam_bot.browser import BrowserOptions
from exam_bot.domain import ExamNumber, ExamQuestion, QuestionKind, Selection
from exam_bot.sample import sample_site_adapter
from exam_bot.testing.contracts import ExamSiteContract

pytestmark = pytest.mark.browser


class TestSampleSiteAdapterContract(ExamSiteContract):
    @pytest.fixture(autouse=True)
    def _url(self, sample_site_url: str) -> None:
        self.url = sample_site_url

    def make_site(self) -> tuple[ExamSite, ExamNumber]:
        return sample_site_adapter(self.url, BrowserOptions.from_env()), ExamNumber(1)


@pytest.fixture
def adapter(sample_site_url: str) -> ConfiguredSiteAdapter:
    return sample_site_adapter(sample_site_url, BrowserOptions.from_env())


def test_presents_the_questions_with_their_kind_and_options(adapter: ConfiguredSiteAdapter) -> None:
    kinds = []
    with adapter.open_attempt(ExamNumber(1)) as session:
        first = session.next_question()
        assert first is not None
        assert first.text == "Which keyword starts the definition of a function in Python?"
        assert first.options == ("def", "function", "fn")
        current: ExamQuestion | None = first
        while current is not None:
            kinds.append(current.kind)
            session.answer(Selection.of(current, current.options[:1]))
            current = session.next_question()
        session.grade()

    assert kinds == [
        QuestionKind.RADIO,
        QuestionKind.CHECK,
        QuestionKind.RADIO_BOOL,
        QuestionKind.RADIO,
        QuestionKind.CHECK,
    ]


def test_grading_reports_verdicts_only_for_what_was_selected(
    adapter: ConfiguredSiteAdapter,
) -> None:
    with adapter.open_attempt(ExamNumber(1)) as session:
        while (question := session.next_question()) is not None:
            session.answer(Selection.of(question, question.options[:1]))
        graded = session.grade()

    by_question = {g.question: g for g in graded}
    q1 = by_question["Which keyword starts the definition of a function in Python?"]
    assert [(v.option, v.is_correct) for v in q1.verdicts] == [("def", True)]
    assert q1.is_correct
    q2 = by_question["Which of these are built-in Python collection types?"]
    assert [(v.option, v.is_correct) for v in q2.verdicts] == [("list", True)]
    assert not q2.is_correct  # right option, but "dict" was missed
    q4 = by_question["What does len([10, 20, 30]) return?"]
    assert [(v.option, v.is_correct) for v in q4.verdicts] == [("2", False)]


def test_the_observer_is_told_about_each_step(sample_site_url: str) -> None:
    steps: list[str] = []
    adapter = sample_site_adapter(
        sample_site_url, BrowserOptions.from_env(), on_step=lambda step, _page: steps.append(step)
    )

    with adapter.open_attempt(ExamNumber(2)) as session:
        while (question := session.next_question()) is not None:
            session.answer(Selection.of(question, question.options[:1]))
        session.grade()

    assert steps[0] == "opened"
    assert steps.count("question") == 4
    assert steps.count("selected") == 4
    assert steps[-1] == "graded"
