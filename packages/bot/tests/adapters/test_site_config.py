"""The site configuration is validated before any browser starts (no browser needed here)."""

import copy
import tomllib
from pathlib import Path

import pytest

from exam_bot.adapters.site_config import (
    SiteConfig,
    SiteConfigError,
    load_site_config,
    parse_site_config,
)
from exam_bot.domain import ExamNumber, QuestionKind
from exam_bot.sample_server import SITE_DIR

SAMPLE_TOML = Path(str(SITE_DIR)) / "site.toml"


def sample_data() -> dict[str, dict[str, object]]:
    with SAMPLE_TOML.open("rb") as handle:
        return tomllib.load(handle)


def without(path: str) -> dict[str, dict[str, object]]:
    """The sample configuration with one dotted key removed."""
    data = copy.deepcopy(sample_data())
    *sections, key = path.split(".")
    target: dict[str, object] = data  # type: ignore[assignment]
    for section in sections:
        target = target[section]  # type: ignore[assignment]
    del target[key]
    return data


def with_value(path: str, value: object) -> dict[str, dict[str, object]]:
    data = copy.deepcopy(sample_data())
    *sections, key = path.split(".")
    target: dict[str, object] = data  # type: ignore[assignment]
    for section in sections:
        target = target[section]  # type: ignore[assignment]
    target[key] = value
    return data


def test_the_shipped_example_for_the_invented_sample_site_is_valid() -> None:
    config = load_site_config(SAMPLE_TOML)

    assert isinstance(config, SiteConfig)
    assert config.name == "invented-sample-site"
    assert config.questions.text == "#question-text"
    assert config.navigation.next == "#next"


@pytest.mark.parametrize(
    "key",
    [
        "site.exam_url",
        "questions.text",
        "questions.option",
        "navigation.next",
        "results.ready",
        "feedback.entry",
        "feedback.question",
        "feedback.option",
        "feedback.option_text",
        "feedback.option_correct",
        "feedback.option_wrong",
        "feedback.entry_correct",
    ],
)
def test_a_missing_required_key_is_named(key: str) -> None:
    with pytest.raises(SiteConfigError, match=rf"{key}.*required"):
        parse_site_config(without(key))


def test_a_missing_section_is_named() -> None:
    data = sample_data()
    del data["navigation"]

    with pytest.raises(SiteConfigError, match=r"navigation.*required"):
        parse_site_config(data)


def test_a_misspelled_key_is_refused_instead_of_ignored() -> None:
    with pytest.raises(SiteConfigError, match=r"questions\.txt.*unknown"):
        parse_site_config(with_value("questions.txt", "#q"))


def test_an_unknown_section_is_refused() -> None:
    data = sample_data()
    data["stealth"] = {"rotate_user_agent": True}

    with pytest.raises(SiteConfigError, match=r"stealth.*unknown"):
        parse_site_config(data)


def test_a_selector_must_be_a_non_empty_string() -> None:
    with pytest.raises(SiteConfigError, match=r"questions\.text.*non-empty string"):
        parse_site_config(with_value("questions.text", 3))
    with pytest.raises(SiteConfigError, match=r"navigation\.next.*non-empty string"):
        parse_site_config(with_value("navigation.next", "  "))


def test_the_owner_must_confirm_they_may_automate_the_site() -> None:
    with pytest.raises(SiteConfigError, match=r"permission_confirmed"):
        parse_site_config(with_value("site.permission_confirmed", False))
    with pytest.raises(SiteConfigError, match=r"permission_confirmed"):
        parse_site_config(without("site.permission_confirmed"))


def test_the_exam_url_must_have_the_exam_placeholder_and_no_other() -> None:
    with pytest.raises(SiteConfigError, match=r"\{exam\}"):
        parse_site_config(with_value("site.exam_url", "{base_url}/index.html"))
    with pytest.raises(SiteConfigError, match=r"\{token\}"):
        parse_site_config(with_value("site.exam_url", "{base_url}/{exam}/{token}"))


def test_the_timeout_must_be_a_positive_integer() -> None:
    with pytest.raises(SiteConfigError, match=r"site\.timeout_ms.*positive integer"):
        parse_site_config(with_value("site.timeout_ms", 0))
    with pytest.raises(SiteConfigError, match=r"site\.timeout_ms.*positive integer"):
        parse_site_config(with_value("site.timeout_ms", "soon"))


def test_the_kind_source_must_be_known() -> None:
    with pytest.raises(SiteConfigError, match=r"questions\.kind\.source.*attribute.*input"):
        parse_site_config(with_value("questions.kind.source", "guess"))


def test_the_attribute_kind_source_needs_its_selector_and_attribute() -> None:
    data = without("questions.kind.attribute")

    with pytest.raises(SiteConfigError, match=r"questions\.kind\.attribute.*required"):
        parse_site_config(data)


def test_a_kind_mapping_may_only_name_known_kinds() -> None:
    data = with_value("questions.kind.values", {"single": "RADIO", "many": "PICK_ANY"})

    with pytest.raises(SiteConfigError, match=r"PICK_ANY.*RADIO.*CHECK.*RADIO_BOOL"):
        parse_site_config(data)


def test_the_exam_address_is_built_from_the_exam_and_the_base_url() -> None:
    config = load_site_config(SAMPLE_TOML)

    assert (
        config.exam_address(ExamNumber(2), base_url="http://127.0.0.1:5000/")
        == "http://127.0.0.1:5000/index.html?exam=2"
    )


def test_a_base_url_is_needed_when_the_template_uses_one() -> None:
    config = load_site_config(SAMPLE_TOML)

    with pytest.raises(SiteConfigError, match=r"base_url"):
        config.exam_address(ExamNumber(1), base_url=None)


def test_a_base_url_written_in_the_file_is_used_when_none_is_given() -> None:
    config = parse_site_config(with_value("site.base_url", "http://127.0.0.1:5001"))

    assert config.exam_address(ExamNumber(1), base_url=None) == (
        "http://127.0.0.1:5001/index.html?exam=1"
    )
    assert config.exam_address(ExamNumber(1), base_url="http://127.0.0.1:9") == (
        "http://127.0.0.1:9/index.html?exam=1"
    )


@pytest.mark.parametrize("bad", ["file:///etc/passwd", "javascript:alert(1)", "ftp://x/y", "x.y"])
def test_only_http_and_https_addresses_are_used(bad: str) -> None:
    config = parse_site_config(with_value("site.exam_url", f"{bad}?exam={{exam}}"))

    with pytest.raises(SiteConfigError, match=r"http or https"):
        config.exam_address(ExamNumber(1), base_url=None)


def test_the_optional_parts_have_calm_defaults() -> None:
    config = load_site_config(SAMPLE_TOML)

    assert config.questions.kind.source == "attribute"
    assert config.questions.kind.value_map == {}
    assert config.timeout_ms == 10_000
    assert config.text.strip_prefixes == ()
    assert QuestionKind("RADIO") is QuestionKind.RADIO


def test_a_missing_file_and_a_broken_file_are_reported_with_their_path(tmp_path: Path) -> None:
    with pytest.raises(SiteConfigError, match=r"nope\.toml.*cannot be read"):
        load_site_config(tmp_path / "nope.toml")

    broken = tmp_path / "broken.toml"
    broken.write_text("[site\nname = ", encoding="utf-8")
    with pytest.raises(SiteConfigError, match=r"broken\.toml.*not valid TOML"):
        load_site_config(broken)
