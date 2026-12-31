"""The configured-site connector drives a real browser from a configuration file alone.

Every test runs against the invented sample site served on 127.0.0.1, described by the shipped
example (``sample_site/site.toml``) or by a variation of it that exercises another part of the
navigation: a start screen, a finish confirmation, a separate finish button, the kind read from
the input type. These tests need a browser (CI installs Chromium; locally set
EXAM_BOT_BROWSER_CHANNEL=chrome).
"""

import copy
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from exam_bot.adapters.configured_site import ConfiguredSiteAdapter
from exam_bot.adapters.site_config import SiteConfig, SiteConfigError, parse_site_config
from exam_bot.application.ports import ExamNotFoundError, ExamSite, SiteError
from exam_bot.browser import BrowserOptions
from exam_bot.domain import ExamNumber, ExamQuestion, QuestionKind, Selection
from exam_bot.sample_server import SITE_DIR
from exam_bot.testing.contracts import ExamSiteContract

pytestmark = pytest.mark.browser

type Data = dict[str, dict[str, Any]]
type Variation = Callable[[Data], None]

SAMPLE_TOML = Path(str(SITE_DIR)) / "site.toml"
FIRST_QUESTION = "Which keyword starts the definition of a function in Python?"


def sample_data() -> Data:
    with SAMPLE_TOML.open("rb") as handle:
        return tomllib.load(handle)


def guided(data: Data) -> None:
    """A start screen with two steps, and a confirmation after the last question."""
    data["site"]["exam_url"] = "{base_url}/index.html?exam={exam}&flow=guided"
    data["start"] = {"steps": ["#start", "#start-confirm"]}
    data["navigation"]["finish_confirm"] = "#confirm-finish"


def separate_finish_button(data: Data) -> None:
    """The next button and the finish button are told apart by what they say."""
    data["navigation"]["next"] = "#next:has-text('Next question')"
    data["navigation"]["finish"] = "#next:has-text('Finish exam')"


def kind_from_the_input_type(data: Data) -> None:
    data["questions"]["kind"] = {"source": "input", "boolean_options": ["True", "False"]}


def options_found_by_other_selectors(data: Data) -> None:
    data["questions"]["option"] = "ul.options > li"
    data["questions"]["option_text"] = "span"
    data["questions"]["option_control"] = "input[name='option']"
    data["feedback"]["option"] = "ul > li"


def everything_at_once(data: Data) -> None:
    guided(data)
    separate_finish_button(data)
    kind_from_the_input_type(data)
    options_found_by_other_selectors(data)


VARIATIONS: dict[str, Variation] = {
    "the shipped example": lambda _data: None,
    "start screen and finish confirmation": guided,
    "every option changed": everything_at_once,
}


def timeout_ms_short(data: Data) -> None:
    data["site"]["timeout_ms"] = 1500


def take_the_whole_attempt(adapter: ConfiguredSiteAdapter) -> None:
    with adapter.open_attempt(ExamNumber(1)) as session:
        while (question := session.next_question()) is not None:
            session.answer(Selection.of(question, question.options[:1]))
        session.grade()


def config_with(*variations: Variation, **changes: object) -> SiteConfig:
    data = copy.deepcopy(sample_data())
    for variation in variations:
        variation(data)
    for dotted, value in changes.items():
        section, key = dotted.split("__")
        data[section][key] = value
    return parse_site_config(data)


@pytest.fixture(params=list(VARIATIONS), ids=list(VARIATIONS))
def adapter(request: pytest.FixtureRequest, sample_site_url: str) -> ConfiguredSiteAdapter:
    config = config_with(VARIATIONS[request.param])
    return ConfiguredSiteAdapter(config, sample_site_url, BrowserOptions.from_env())


class TestConfiguredSiteAdapterContract(ExamSiteContract):
    @pytest.fixture(autouse=True)
    def _url(self, sample_site_url: str) -> None:
        self.url = sample_site_url

    def make_site(self) -> tuple[ExamSite, ExamNumber]:
        return (
            ConfiguredSiteAdapter(
                config_with(everything_at_once), self.url, BrowserOptions.from_env()
            ),
            ExamNumber(1),
        )


def test_presents_the_questions_with_their_kind_and_options(adapter: ConfiguredSiteAdapter) -> None:
    kinds = []
    with adapter.open_attempt(ExamNumber(1)) as session:
        first = session.next_question()
        assert first is not None
        assert first.text == FIRST_QUESTION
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


def test_several_answers_are_all_selected_and_graded(adapter: ConfiguredSiteAdapter) -> None:
    with adapter.open_attempt(ExamNumber(1)) as session:
        while (question := session.next_question()) is not None:
            if question.kind is QuestionKind.CHECK:
                chosen = question.options[:2]
            else:
                chosen = question.options[:1]
            session.answer(Selection.of(question, chosen))
        graded = {g.question: g for g in session.grade()}

    collections = graded["Which of these are built-in Python collection types?"]
    assert [(v.option, v.is_correct) for v in collections.verdicts] == [
        ("list", True),
        ("dict", True),
    ]
    assert collections.is_correct


def test_grading_reports_verdicts_only_for_what_was_selected(
    adapter: ConfiguredSiteAdapter,
) -> None:
    with adapter.open_attempt(ExamNumber(1)) as session:
        while (question := session.next_question()) is not None:
            session.answer(Selection.of(question, question.options[:1]))
        graded = session.grade()

    by_question = {g.question: g for g in graded}
    q1 = by_question[FIRST_QUESTION]
    assert [(v.option, v.is_correct) for v in q1.verdicts] == [("def", True)]
    assert q1.is_correct
    q2 = by_question["Which of these are built-in Python collection types?"]
    assert [(v.option, v.is_correct) for v in q2.verdicts] == [("list", True)]
    assert not q2.is_correct  # right option, but "dict" was missed
    q4 = by_question["What does len([10, 20, 30]) return?"]
    assert [(v.option, v.is_correct) for v in q4.verdicts] == [("2", False)]


def test_a_prefix_the_site_puts_before_a_question_is_removed_everywhere(
    sample_site_url: str,
) -> None:
    data = copy.deepcopy(sample_data())
    data["text"] = {"strip_prefixes": ["True or False: "]}
    adapter = ConfiguredSiteAdapter(
        parse_site_config(data), sample_site_url, BrowserOptions.from_env()
    )
    asked: list[str] = []

    with adapter.open_attempt(ExamNumber(1)) as session:
        while (question := session.next_question()) is not None:
            asked.append(question.text)
            session.answer(Selection.of(question, question.options[:1]))
        graded = session.grade()

    assert asked[2] == "a Python list can be changed after it is created."
    assert [g.question for g in graded] == asked


def test_the_observer_is_told_about_each_step(sample_site_url: str) -> None:
    steps: list[str] = []
    adapter = ConfiguredSiteAdapter(
        config_with(guided),
        sample_site_url,
        BrowserOptions.from_env(),
        on_step=lambda step, _page: steps.append(step),
    )

    with adapter.open_attempt(ExamNumber(2)) as session:
        while (question := session.next_question()) is not None:
            session.answer(Selection.of(question, question.options[:1]))
        session.grade()

    assert steps[0] == "opened"
    assert steps.count("question") == 4
    assert steps.count("selected") == 4
    assert steps[-1] == "graded"


def test_an_unknown_exam_is_reported_with_the_configured_marker(sample_site_url: str) -> None:
    adapter = ConfiguredSiteAdapter(config_with(), sample_site_url, BrowserOptions.from_env())

    with (
        pytest.raises(ExamNotFoundError, match="no exam 9999"),
        adapter.open_attempt(ExamNumber(9999)),
    ):
        pass


@pytest.mark.parametrize(
    ("change", "key"),
    [
        ({"questions__text": "#nothing-like-this"}, "questions.text"),
        ({"results__ready": "#nothing-like-this"}, "results.ready"),
        ({"navigation__next": "#nothing-like-this"}, "navigation.next"),
    ],
)
def test_a_selector_that_matches_nothing_is_reported_with_its_key(
    sample_site_url: str, change: dict[str, str], key: str
) -> None:
    config = config_with(timeout_ms_short, **change)
    adapter = ConfiguredSiteAdapter(config, sample_site_url, BrowserOptions.from_env())

    with pytest.raises(SiteError) as error:
        take_the_whole_attempt(adapter)

    assert key in str(error.value)
    assert "#nothing-like-this" in str(error.value)
    assert "1500 ms" in str(error.value)


def test_options_that_match_nothing_are_reported_with_their_key(sample_site_url: str) -> None:
    config = config_with(timeout_ms_short, questions__option="#options li.missing")
    adapter = ConfiguredSiteAdapter(config, sample_site_url, BrowserOptions.from_env())

    with (
        pytest.raises(SiteError, match=r"questions\.option.*li\.missing"),
        adapter.open_attempt(ExamNumber(1)) as session,
    ):
        session.next_question()


def test_a_kind_value_without_a_mapping_is_read_as_it_is(sample_site_url: str) -> None:
    data = copy.deepcopy(sample_data())
    data["questions"]["kind"]["values"] = {"CHECK": "CHECK"}
    adapter = ConfiguredSiteAdapter(
        parse_site_config(data), sample_site_url, BrowserOptions.from_env()
    )

    with adapter.open_attempt(ExamNumber(1)) as session:
        first = session.next_question()

    assert first is not None
    assert first.kind is QuestionKind.RADIO


def test_a_kind_attribute_the_page_does_not_have_is_reported(sample_site_url: str) -> None:
    data = copy.deepcopy(sample_data())
    data["questions"]["kind"]["attribute"] = "data-nope"
    adapter = ConfiguredSiteAdapter(
        parse_site_config(data), sample_site_url, BrowserOptions.from_env()
    )

    with (
        pytest.raises(SiteError, match=r"questions\.kind.*data-nope"),
        adapter.open_attempt(ExamNumber(1)) as session,
    ):
        session.next_question()


def test_a_missing_base_url_is_a_configuration_error_before_any_browser_starts() -> None:
    adapter = ConfiguredSiteAdapter(config_with(), None, BrowserOptions.from_env())

    with pytest.raises(SiteConfigError, match="base_url"), adapter.open_attempt(ExamNumber(1)):
        pass


def test_a_next_button_that_changes_nothing_is_reported_instead_of_waiting_forever(
    sample_site_url: str,
) -> None:
    config = config_with(timeout_ms_short, navigation__next=".badge")
    adapter = ConfiguredSiteAdapter(config, sample_site_url, BrowserOptions.from_env())

    with pytest.raises(SiteError, match=r"navigation\.next.*did not change.*1500 ms"):
        take_the_whole_attempt(adapter)
