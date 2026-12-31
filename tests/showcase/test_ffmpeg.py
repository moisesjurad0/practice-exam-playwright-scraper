"""ffmpeg command lines and the small pure helpers around them (nothing here runs ffmpeg)."""

from pathlib import Path

import pytest

from showcase_video.cutlist import Cut, GifSettings
from showcase_video.ffmpeg import (
    collapse_repeats,
    concat_list,
    contact_sheet_command,
    frames_command,
    gif_command,
    mp4_command,
    palette_command,
    parse_duration,
    webm_command,
)

FF = "ffmpeg"
SETTINGS = GifSettings(width=1200, fps=10, colors=256)


def test_a_cut_becomes_frames_at_the_gif_rate_width_and_speed() -> None:
    command = frames_command(
        FF, Path("v.webm"), Cut(2.0, 6.0, 2.0, ""), SETTINGS, Path("o/%05d.png")
    )
    assert command == [
        FF, "-v", "error", "-y",
        "-ss", "2.0", "-t", "4.0", "-i", "v.webm",
        "-vf", "setpts=PTS/2.0,fps=10,scale=1200:-2:flags=lanczos",
        str(Path("o/%05d.png")),
    ]  # fmt: skip


def test_input_seeking_comes_before_the_input_so_the_cut_starts_where_asked() -> None:
    command = frames_command(FF, Path("v.webm"), Cut(1.5, 2.0, 1.0, ""), SETTINGS, Path("o/%d.png"))
    assert command.index("-ss") < command.index("-i")
    assert command[command.index("-t") + 1] == "0.5"


def test_the_contact_sheet_is_one_small_frame_per_second() -> None:
    command = contact_sheet_command(FF, Path("v.webm"), Path("o/%04d.png"))
    assert command[-3:] == ["-vf", "fps=1,scale=480:-2", str(Path("o/%04d.png"))]


def test_the_palette_is_made_for_this_gif_alone_in_a_pass_that_keeps_no_frames() -> None:
    command = palette_command(FF, Path("list.txt"), SETTINGS, Path("p.png"))
    assert command[command.index("-vf") + 1] == "palettegen=max_colors=256:stats_mode=full"
    assert command[command.index("-f") + 1] == "concat"
    assert command[-3:] == ["-frames:v", "1", "p.png"]


def test_the_gif_is_drawn_with_that_palette() -> None:
    command = gif_command(FF, Path("list.txt"), Path("p.png"), Path("demo.gif"))
    assert command.count("-i") == 2
    assert command[command.index("-lavfi") + 1] == (
        "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
    )
    assert command[-3:] == ["-loop", "0", "demo.gif"]


def test_the_palette_size_follows_the_settings() -> None:
    command = palette_command(FF, Path("l.txt"), GifSettings(1200, 10, 128), Path("p.png"))
    assert "max_colors=128" in command[command.index("-vf") + 1]


def test_the_master_webm_joins_the_attempts_without_losing_size() -> None:
    command = webm_command(FF, Path("list.txt"), Path("master.webm"))
    assert command[command.index("-c:v") + 1] == "libvpx-vp9"
    assert command[command.index("-crf") + 1] == "24"
    assert command[command.index("-f") + 1] == "concat"
    assert command[-1] == "master.webm"


def test_the_mp4_plays_on_windows_and_phones() -> None:
    command = mp4_command(FF, Path("master.webm"), Path("master.mp4"))
    assert command[command.index("-c:v") + 1] == "libx264"
    assert command[command.index("-pix_fmt") + 1] == "yuv420p"
    assert "+faststart" in command


def test_a_concat_list_names_each_file_and_its_duration() -> None:
    text = concat_list([(Path("a.png"), 0.5), (Path("b.png"), 2.0)])
    assert text.splitlines() == [
        "file 'a.png'", "duration 0.5", "file 'b.png'", "duration 2.0", "file 'b.png'",
    ]  # fmt: skip


def test_a_concat_list_quotes_and_uses_forward_slashes() -> None:
    text = concat_list([(Path("C:/it's/a.png"), 1.0)])
    assert text.splitlines()[0] == "file 'C:/it'\\''s/a.png'"


def test_consecutive_equal_frames_merge_into_one_that_lasts_longer() -> None:
    frames = [("x", 0.1), ("x", 0.1), ("y", 0.1), ("x", 0.1), ("x", 0.1), ("x", 0.1)]
    assert collapse_repeats(frames) == [
        ("x", pytest.approx(0.2)),
        ("y", 0.1),
        ("x", pytest.approx(0.3)),
    ]


def test_collapsing_nothing_gives_nothing() -> None:
    assert collapse_repeats([]) == []


def test_reads_the_duration_ffmpeg_prints() -> None:
    stderr = "Input #0, matroska\n  Duration: 00:01:02.50, start: 0.000000, bitrate: 411 kb/s\n"
    assert parse_duration(stderr) == pytest.approx(62.5)


def test_a_missing_duration_is_an_error() -> None:
    with pytest.raises(ValueError, match="no duration"):
        parse_duration("Duration: N/A")


def test_a_video_list_names_each_file_once_in_order() -> None:
    from showcase_video.ffmpeg import video_list

    assert video_list([Path("a.webm"), Path("b.webm")]).splitlines() == [
        "file 'a.webm'",
        "file 'b.webm'",
    ]


def test_reads_the_frame_size_ffmpeg_prints() -> None:
    from showcase_video.ffmpeg import parse_size

    stderr = (
        "  Stream #0:0(eng): Video: vp9 (Profile 0), yuv420p(tv, progressive), 1520x1280, SAR 1:1"
    )
    assert parse_size(stderr) == (1520, 1280)
    with pytest.raises(ValueError, match="no video size"):
        parse_size("Stream #0:0: Audio: opus")
