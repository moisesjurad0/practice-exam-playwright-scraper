from pathlib import Path

import pytest

from exam_bot.cli import main
from exam_bot.sample_server import SITE_DIR

SAMPLE_TOML = Path(str(SITE_DIR)) / "site.toml"


def test_run_prints_each_attempt_and_the_verdict(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["run", "--exam", "1", "--site", "simulated"])

    out = capsys.readouterr().out
    assert code == 0
    assert "attempt 1: 2/5 (40%)" in out
    assert "attempt 2: 5/5 (100%)" in out
    assert "mastered exam 1 in 2 attempts" in out


def test_run_with_guess_only_reports_that_it_did_not_master_the_exam(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        ["run", "--exam", "1", "--site", "simulated", "--strategy", "guess-only", "--attempts", "2"]
    )

    assert code == 1
    assert "not mastered after 2 attempts" in capsys.readouterr().out


def test_what_a_file_store_learned_is_used_by_the_next_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    args = [
        "run",
        "--exam",
        "1",
        "--site",
        "simulated",
        "--store",
        "file",
        "--store-path",
        str(tmp_path / "a.json"),
    ]
    main(args)
    capsys.readouterr()

    main(args)

    assert "mastered exam 1 in 1 attempt" in capsys.readouterr().out


def test_an_exam_number_below_one_is_rejected(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["run", "--exam", "0", "--site", "simulated"])

    assert stop.value.code == 2
    assert "positive" in capsys.readouterr().err


def test_the_sample_site_needs_an_address_or_serve_sample(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["run", "--exam", "1"])

    assert stop.value.code == 2
    assert "--site-url or --serve-sample" in capsys.readouterr().err


@pytest.mark.browser
def test_run_in_a_real_browser_against_the_sample_site(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(["run", "--exam", "1", "--serve-sample"])

    assert code == 0
    assert "mastered exam 1 in 2 attempts" in capsys.readouterr().out


def test_the_configured_site_needs_site_config_on_the_command_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["run", "--exam", "1", "--site", "configured", "--serve-sample"])

    assert stop.value.code == 2
    assert "--site-config" in capsys.readouterr().err


def test_an_invalid_site_configuration_is_refused_with_the_file_and_the_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    broken = tmp_path / "mine.toml"
    broken.write_text("[site]\nexam_url = 'http://127.0.0.1/{exam}'\n", encoding="utf-8")

    with pytest.raises(SystemExit) as stop:
        main(["run", "--site", "configured", "--site-config", str(broken)])

    assert stop.value.code == 2
    err = capsys.readouterr().err
    assert "mine.toml" in err
    assert "permission_confirmed" in err


@pytest.mark.browser
def test_run_in_a_real_browser_from_a_site_configuration_file(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        ["run", "--site", "configured", "--site-config", str(SAMPLE_TOML), "--serve-sample"]
    )

    assert code == 0
    assert "mastered exam 1 in 2 attempts" in capsys.readouterr().out


@pytest.mark.browser
def test_a_selector_that_matches_nothing_stops_the_run_with_a_clear_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = SAMPLE_TOML.read_text(encoding="utf-8")
    text = text.replace('text = "#question-text"', 'text = "#no-such-element"').replace(
        "timeout_ms = 10000", "timeout_ms = 1500"
    )
    own = tmp_path / "wrong.toml"
    own.write_text(text, encoding="utf-8")

    code = main(["run", "--site", "configured", "--site-config", str(own), "--serve-sample"])

    assert code == 1
    err = capsys.readouterr().err
    assert "questions.text" in err
    assert "#no-such-element" in err


def test_an_exam_the_site_does_not_have_is_reported_without_a_traceback(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(["run", "--exam", "9999", "--site", "simulated"])

    assert code == 1
    assert "error: the site has no exam 9999" in capsys.readouterr().err
