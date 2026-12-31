"""Record the complete, uncut run of the bot on the invented sample exam, as video.

Playwright records one video per attempt (``record_video_dir``); this script joins them into one
master video (``master.webm``, plus ``master.mp4`` for players) and writes ``run.json`` with the
real numbers of the run. The GIF is derived from the master by ``scripts/build_gif.py``.

    uv run python scripts/record_video.py --copy-to ../videos/exam-bot

The page is drawn at zoom 2 in a 1520 x 1280 viewport (same layout as 760 x 640, sharper pixels),
slowed down so a person can follow it. Everything runs on 127.0.0.1. Needs about 1 GB free memory.
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import imageio_ffmpeg
import uvicorn
from playwright.sync_api import Page

from exam_api.adapters.memory import InMemoryAnswerStore
from exam_api.entrypoints.local import create_app
from exam_bot.adapters.http_store import HttpAnswerStore
from exam_bot.application import LearnExam
from exam_bot.browser import BrowserOptions
from exam_bot.domain import ExamNumber, FirstOptionGuesser, KnowledgeFirst
from exam_bot.sample import sample_site_adapter
from exam_bot.sample_server import serve_sample_site
from showcase_video.ffmpeg import mp4_command, video_list, webm_command

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "recordings" / "latest"
PAGE_ZOOM = 2.0
SLOW_MO_MS = 450
HOLD_MS = {"opened": 1800, "selected": 500, "graded": 4500}
MIN_FREE_MEMORY_MB = 1024


def free_memory_mb() -> float | None:
    """Free physical memory in MB on Windows; ``None`` where this cannot be read."""
    if sys.platform != "win32":
        return None
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [
            ("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
            ("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong),
            ("page_total", ctypes.c_ulonglong), ("page_free", ctypes.c_ulonglong),
            ("virtual_total", ctypes.c_ulonglong), ("virtual_free", ctypes.c_ulonglong),
            ("extended", ctypes.c_ulonglong),
        ]  # fmt: skip

    status = Status()
    status.length = ctypes.sizeof(Status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))  # type: ignore[attr-defined]
    return status.free / 1024 / 1024


def wait_for_memory(minutes: float = 10) -> None:
    deadline = time.monotonic() + minutes * 60
    while (free := free_memory_mb()) is not None and free < MIN_FREE_MEMORY_MB:
        if time.monotonic() > deadline:
            msg = f"only {free:.0f} MB free after {minutes} minutes; not recording"
            raise SystemExit(msg)
        print(f"waiting for memory: {free:.0f} MB free, need {MIN_FREE_MEMORY_MB}")
        time.sleep(15)


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def record(out: Path) -> dict[str, object]:
    raw = out / "attempts"
    shutil.rmtree(out, ignore_errors=True)
    raw.mkdir(parents=True)
    port = _free_port()
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(InMemoryAnswerStore()), host="127.0.0.1", port=port, log_level="warning"
        )
    )
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    api_url = f"http://127.0.0.1:{port}"
    videos: list[Path] = []

    def observe(step: str, page: Page) -> None:
        if step == "opened" and page.video is not None:
            videos.append(Path(page.video.path()))
        if step in HOLD_MS:
            page.wait_for_timeout(HOLD_MS[step])

    base = BrowserOptions.from_env()
    options = BrowserOptions(
        channel=base.channel,
        slow_mo_ms=SLOW_MO_MS,
        page_zoom=PAGE_ZOOM,
        record_video_dir=raw,
    )
    with serve_sample_site() as site_url:
        learn = LearnExam(
            sample_site_adapter(site_url, options, on_step=observe),
            HttpAnswerStore(api_url),
            KnowledgeFirst(FirstOptionGuesser()),
            max_attempts=3,
        )
        report = learn(ExamNumber(1))
    stored = httpx.get(f"{api_url}/api/v1/questions/").json()["Count"]
    right = httpx.post(
        f"{api_url}/api/v1/questions/search/contains", json={"exam_number": 1, "is_correct": True}
    ).json()["Count"]
    server.should_exit = True
    run: dict[str, object] = {
        "attempts": [
            {
                "correct": a.score.correct,
                "total": a.score.total,
                "percent": a.score.percent,
                "new_facts": a.new_facts,
            }
            for a in report.attempts
        ],
        "stored": stored,
        "stored_correct": right,
        "videos": [str(v) for v in videos],
    }
    (out / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    return run


def join(out: Path, videos: list[Path], ffmpeg: str) -> tuple[Path, Path]:
    listing = out / "videos.txt"
    listing.write_text(video_list(videos), encoding="utf-8")
    master, mp4 = out / "master.webm", out / "master.mp4"
    subprocess.run(webm_command(ffmpeg, listing, master), check=True)
    subprocess.run(mp4_command(ffmpeg, master, mp4), check=True)
    return master, mp4


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--copy-to", type=Path, help="also copy master.webm/.mp4/run.json here")
    args = parser.parse_args()
    os.environ.setdefault("EXAM_BOT_BROWSER_CHANNEL", "chrome")
    wait_for_memory()
    run = record(args.out)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    master, mp4 = join(args.out, [Path(str(v)) for v in run["videos"]], ffmpeg)  # type: ignore[attr-defined]
    print(f"attempts: {run['attempts']}")
    print(f"{master} ({master.stat().st_size / 1024:.0f} KiB), {mp4}")
    if args.copy_to:
        args.copy_to.mkdir(parents=True, exist_ok=True)
        for source in (master, mp4, args.out / "run.json"):
            shutil.copy2(source, args.copy_to / source.name)
        print(f"copied to {args.copy_to}")


if __name__ == "__main__":
    main()
