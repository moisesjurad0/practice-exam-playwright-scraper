from pathlib import Path

import pytest

from exam_bot.adapters.configured_site import ConfiguredSiteAdapter
from exam_bot.adapters.file_store import JsonFileAnswerStore
from exam_bot.adapters.memory_store import InMemoryAnswerStore
from exam_bot.domain import ExamNumber, GuessOnly, KnowledgeFirst
from exam_bot.plugins import (
    ConfigError,
    Settings,
    build_policy,
    build_site,
    build_store,
    learn_exam_from,
)
from exam_bot.sample_server import SITE_DIR


def percents(settings: Settings, exam: int = 1) -> list[int]:
    report = learn_exam_from(settings)(ExamNumber(exam))
    return [a.score.percent for a in report.attempts]


def test_the_defaults_learn_the_sample_exam_in_two_attempts() -> None:
    assert percents(Settings(site="simulated")) == [40, 100]


def test_swapping_the_strategy_by_configuration_removes_the_learning() -> None:
    settings = Settings(site="simulated", strategy="guess-only", max_attempts=3)

    assert percents(settings) == [40, 40, 40]


def test_swapping_the_random_guesser_in_still_masters_the_exam_within_three_attempts() -> None:
    settings = Settings(site="simulated", guesser="random", seed=3)

    report = learn_exam_from(settings)(ExamNumber(1))

    assert report.mastered
    assert len(report.attempts) <= 3


def test_the_store_is_chosen_by_name(tmp_path: Path) -> None:
    assert isinstance(build_store(Settings(store="memory")), InMemoryAnswerStore)
    assert isinstance(
        build_store(Settings(store="file", store_path=tmp_path / "a.json")), JsonFileAnswerStore
    )


def test_a_file_store_makes_the_second_run_perfect_at_once(tmp_path: Path) -> None:
    settings = Settings(site="simulated", store="file", store_path=tmp_path / "a.json")
    percents(settings)

    assert percents(settings) == [100]


def test_the_strategy_is_chosen_by_name() -> None:
    assert isinstance(build_policy(Settings(strategy="learning")), KnowledgeFirst)
    assert isinstance(build_policy(Settings(strategy="guess-only")), GuessOnly)


@pytest.mark.parametrize(
    ("field", "value"),
    [("site", "nope"), ("store", "nope"), ("strategy", "nope"), ("guesser", "nope")],
)
def test_an_unknown_plugin_name_lists_the_valid_ones(field: str, value: str) -> None:
    with pytest.raises(ConfigError, match="choose one of"):
        learn_exam_from(Settings(**{"site": "simulated", field: value}))  # type: ignore[arg-type]


def test_the_file_store_needs_a_path() -> None:
    with pytest.raises(ConfigError, match="store_path"):
        build_store(Settings(store="file"))


def test_the_http_store_needs_an_api_url() -> None:
    with pytest.raises(ConfigError, match="api_url"):
        build_store(Settings(store="http"))


SAMPLE_TOML = Path(str(SITE_DIR)) / "site.toml"


def test_the_sample_site_is_the_connector_with_the_shipped_configuration() -> None:
    site = build_site(Settings(site="sample", site_url="http://127.0.0.1:1"))

    assert isinstance(site, ConfiguredSiteAdapter)


def test_the_configured_site_is_chosen_by_name_and_read_from_a_file() -> None:
    settings = Settings(site="configured", site_config=SAMPLE_TOML, site_url="http://127.0.0.1:1")

    assert isinstance(build_site(settings), ConfiguredSiteAdapter)


def test_the_configured_site_needs_a_configuration_file() -> None:
    with pytest.raises(ConfigError, match="site_config"):
        build_site(Settings(site="configured"))


def test_an_invalid_site_configuration_is_a_config_error_naming_the_file(tmp_path: Path) -> None:
    broken = tmp_path / "site.toml"
    broken.write_text("[site]\nname = 'x'\n", encoding="utf-8")

    with pytest.raises(ConfigError, match=r"site\.toml.*permission_confirmed"):
        build_site(Settings(site="configured", site_config=broken))


def test_the_configured_site_may_take_its_address_from_the_file(tmp_path: Path) -> None:
    text = SAMPLE_TOML.read_text(encoding="utf-8").replace(
        "[site]\n", '[site]\nbase_url = "http://127.0.0.1:1"\n', 1
    )
    own = tmp_path / "site.toml"
    own.write_text(text, encoding="utf-8")

    assert isinstance(
        build_site(Settings(site="configured", site_config=own)), ConfiguredSiteAdapter
    )
