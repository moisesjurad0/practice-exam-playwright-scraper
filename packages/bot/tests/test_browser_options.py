"""Browser settings: a recording folder is optional and comes from the environment."""

from pathlib import Path

import pytest
from playwright.sync_api import Page

from exam_bot.adapters.configured_site import ConfiguredSiteAdapter, page_options
from exam_bot.browser import BrowserOptions
from exam_bot.domain import ExamNumber
from exam_bot.sample import sample_site_adapter


def test_records_no_video_by_default() -> None:
    assert BrowserOptions().record_video_dir is None


def test_reads_the_recording_folder_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("EXAM_BOT_RECORD_VIDEO_DIR", str(tmp_path))
    assert BrowserOptions.from_env().record_video_dir == tmp_path
    monkeypatch.delenv("EXAM_BOT_RECORD_VIDEO_DIR")
    assert BrowserOptions.from_env().record_video_dir is None


@pytest.mark.browser
def test_an_attempt_leaves_a_video_of_the_page_in_the_folder(
    sample_site_url: str, tmp_path: Path
) -> None:
    options = BrowserOptions(
        record_video_dir=tmp_path,
        channel=BrowserOptions.from_env().channel,
    )
    adapter: ConfiguredSiteAdapter = sample_site_adapter(sample_site_url, options)
    with adapter.open_attempt(ExamNumber(1)) as session:
        session.next_question()

    videos = list(tmp_path.glob("*.webm"))
    assert len(videos) == 1
    assert videos[0].stat().st_size > 0


def test_page_zoom_defaults_to_one_and_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert BrowserOptions().page_zoom == 1
    monkeypatch.setenv("EXAM_BOT_PAGE_ZOOM", "2")
    assert BrowserOptions.from_env().page_zoom == 2


def test_page_options_scale_the_viewport_and_the_video_by_the_zoom(tmp_path: Path) -> None:
    options = BrowserOptions(record_video_dir=tmp_path, page_zoom=2)
    assert page_options((760, 640), options) == {
        "viewport": {"width": 1520, "height": 1280},
        "record_video_size": {"width": 1520, "height": 1280},
        "record_video_dir": str(tmp_path),
    }


def test_page_options_without_recording_or_zoom_only_set_the_viewport() -> None:
    assert page_options((760, 640), BrowserOptions()) == {"viewport": {"width": 760, "height": 640}}
    assert page_options(None, BrowserOptions()) == {}


@pytest.mark.browser
def test_a_zoomed_page_is_laid_out_the_same_but_drawn_twice_as_large(sample_site_url: str) -> None:
    seen: list[tuple[object, object]] = []

    def observe(step: str, page: Page) -> None:
        if step == "opened":
            zoom = page.evaluate("getComputedStyle(document.documentElement).zoom")
            seen.append((page.viewport_size, zoom))

    options = BrowserOptions(channel=BrowserOptions.from_env().channel, page_zoom=2)
    with sample_site_adapter(sample_site_url, options, observe).open_attempt(ExamNumber(1)):
        pass

    assert seen == [({"width": 1520, "height": 1280}, "2")]


@pytest.mark.browser
def test_the_last_video_is_finished_when_the_attempt_closes(
    sample_site_url: str, tmp_path: Path
) -> None:
    """Closing the attempt right after grading must not cut the recording short."""
    import subprocess

    import imageio_ffmpeg

    from exam_bot.domain import Selection

    options = BrowserOptions(
        record_video_dir=tmp_path,
        channel=BrowserOptions.from_env().channel,
        page_zoom=2,
        slow_mo_ms=100,
    )

    def hold(step: str, page: Page) -> None:
        if step == "graded":
            page.wait_for_timeout(1500)

    with sample_site_adapter(sample_site_url, options, hold).open_attempt(ExamNumber(1)) as session:
        question = session.next_question()
        while question is not None:
            session.answer(Selection.of(question, question.options[:1]))
            question = session.next_question()
        session.grade()

    (video,) = tmp_path.glob("*.webm")
    info = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", str(video)],
        capture_output=True,
        text=True,
        check=False,
    ).stderr
    assert "Duration: N/A" not in info
    assert video.stat().st_size != 786432  # the size a killed recorder leaves behind
