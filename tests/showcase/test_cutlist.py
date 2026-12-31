"""The cut list: what part of the recording becomes the GIF, how fast, with which caption."""

import textwrap
from pathlib import Path

import pytest

from showcase_video.cutlist import (
    Card,
    Cut,
    CutList,
    CutListError,
    GifSettings,
    Scene,
    gif_seconds,
    load_cutlist,
    parse_cutlist,
)


def parse(text: str, duration: float | None = None) -> CutList:
    return parse_cutlist(textwrap.dedent(text), video_seconds=duration)


MINIMAL = """
    [gif]
    width = 1200
    fps = 10

    [[scene]]
    start = 2.0
    end = 6.0
    speed = 2.0
    caption = "Attempt 1: the bot guesses"
"""


def test_reads_settings_and_one_cut() -> None:
    cutlist = parse(MINIMAL)
    assert cutlist.settings == GifSettings(width=1200, fps=10, colors=256)
    assert cutlist.scenes == [
        Cut(start=2.0, end=6.0, speed=2.0, caption="Attempt 1: the bot guesses")
    ]


def test_speed_defaults_to_one_and_the_caption_may_be_empty() -> None:
    cutlist = parse("""
        [gif]
        width = 1200
        fps = 10
        [[scene]]
        start = 0
        end = 1
    """)
    assert cutlist.scenes == [Cut(start=0.0, end=1.0, speed=1.0, caption="")]


def test_a_card_is_a_title_lines_and_a_hold_in_seconds() -> None:
    cutlist = parse("""
        [gif]
        width = 1200
        fps = 10
        [[scene]]
        card = "Attempt 1 scored {a1_percent}%"
        lines = ["{a1_correct} of {a1_total} right"]
        hold = 3.5
    """)
    assert cutlist.scenes == [
        Card(
            title="Attempt 1 scored {a1_percent}%",
            lines=("{a1_correct} of {a1_total} right",),
            hold=3.5,
        )
    ]


def test_scenes_keep_the_order_of_the_file() -> None:
    cutlist = parse("""
        [gif]
        width = 1200
        fps = 10
        [[scene]]
        card = "first"
        hold = 1
        [[scene]]
        start = 0
        end = 1
        [[scene]]
        card = "last"
        hold = 1
    """)
    assert [type(scene) for scene in cutlist.scenes] == [Card, Cut, Card]


@pytest.mark.parametrize(
    ("scene", "message"),
    [
        ("start = 5\nend = 5", "end must be after start"),
        ("start = 6\nend = 5", "end must be after start"),
        ("start = -1\nend = 5", "start must not be negative"),
        ("start = 0\nend = 5\nspeed = 0", "speed must be between"),
        ("start = 0\nend = 5\nspeed = 40", "speed must be between"),
        ("start = 0", "needs start and end, or card"),
        ("card = 'x'", "a card needs hold"),
        ("card = 'x'\nhold = 0", "hold must be positive"),
        ("start = 0\nend = 5\ncard = 'x'\nhold = 1", "either a cut or a card"),
        ("start = 0\nend = 5\ncaption = 'x'\nbogus = 1", "unknown key"),
    ],
)
def test_rejects_a_bad_scene_and_names_which_one(scene: str, message: str) -> None:
    text = "[gif]\nwidth = 1200\nfps = 10\n[[scene]]\nstart = 0\nend = 1\n[[scene]]\n" + scene
    with pytest.raises(CutListError, match=rf"scene 2.*{message}"):
        parse_cutlist(text, video_seconds=None)


def test_rejects_a_cut_past_the_end_of_the_video() -> None:
    with pytest.raises(CutListError, match=r"scene 1.*ends at 6.0 s but the video lasts 5.0 s"):
        parse(MINIMAL, duration=5.0)


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ("width = 100\nfps = 10", "width must be between"),
        ("width = 1200\nfps = 0", "fps must be between"),
        ("width = 1200\nfps = 10\ncolors = 1", "colors must be between"),
        ("width = 1200", "needs width and fps"),
    ],
)
def test_rejects_bad_gif_settings(settings: str, message: str) -> None:
    text = f"[gif]\n{settings}\n[[scene]]\nstart = 0\nend = 1\n"
    with pytest.raises(CutListError, match=message):
        parse_cutlist(text, video_seconds=None)


def test_rejects_an_empty_cut_list_and_invalid_toml() -> None:
    with pytest.raises(CutListError, match="no scenes"):
        parse_cutlist("[gif]\nwidth = 1200\nfps = 10\n", video_seconds=None)
    with pytest.raises(CutListError, match="not valid TOML"):
        parse_cutlist("[gif\n", video_seconds=None)


def test_a_cut_plays_for_its_length_divided_by_its_speed_and_a_card_for_its_hold() -> None:
    scenes: list[Scene] = [Cut(2.0, 6.0, 2.0, ""), Cut(0.0, 3.0, 1.0, ""), Card("t", (), 4.5)]
    assert gif_seconds(scenes) == pytest.approx(9.5)


def test_loads_the_file_from_disk(tmp_path: Path) -> None:
    path = tmp_path / "cutlist.toml"
    path.write_text(textwrap.dedent(MINIMAL), encoding="utf-8")
    assert load_cutlist(path).settings.width == 1200
