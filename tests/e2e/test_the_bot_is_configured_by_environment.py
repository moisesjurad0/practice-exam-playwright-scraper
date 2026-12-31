"""A container has no command line to edit: the store and the API address come from the environment.

``EXAM_BOT_STORE`` and ``EXAM_BOT_API_URL`` are what the Terraform host writes to ``.env``
(``container_env``), and docker compose passes to the bot. A flag on the command line still wins.
"""

from pathlib import Path

import httpx
import pytest

from exam_bot.cli import main


def stored_records(api_url: str) -> int:
    return int(httpx.get(f"{api_url}/api/v1/questions/").json()["Count"])


def test_the_store_and_the_api_address_come_from_the_environment(
    api_url: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("EXAM_BOT_STORE", "http")
    monkeypatch.setenv("EXAM_BOT_API_URL", api_url)

    code = main(["run", "--exam", "1", "--site", "simulated"])

    assert code == 0
    assert "mastered exam 1 in 2 attempts" in capsys.readouterr().out
    assert stored_records(api_url) == 14


def test_a_flag_wins_over_the_environment(
    api_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EXAM_BOT_STORE", "http")
    monkeypatch.setenv("EXAM_BOT_API_URL", api_url)

    main(["run", "--exam", "1", "--site", "simulated", "--store", "memory"])

    assert stored_records(api_url) == 0


def test_an_unknown_store_in_the_environment_lists_the_valid_ones(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("EXAM_BOT_STORE", "nope")

    with pytest.raises(SystemExit) as stop:
        main(["run", "--exam", "1", "--site", "simulated"])

    assert stop.value.code == 2
    assert "choose one of" in capsys.readouterr().err


def test_without_the_environment_the_defaults_are_unchanged(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("EXAM_BOT_STORE", raising=False)
    monkeypatch.delenv("EXAM_BOT_API_URL", raising=False)

    assert main(["run", "--exam", "1", "--site", "simulated"]) == 0
    assert "attempt 2: 5/5 (100%)" in capsys.readouterr().out
