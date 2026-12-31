"""Browser settings shared by every adapter that drives a real browser."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class BrowserOptions:
    headless: bool = True
    channel: str | None = None
    """Use an installed browser (for example ``"chrome"``) instead of Playwright's Chromium."""
    slow_mo_ms: int = 0
    """Pause between browser actions, so a human can follow a recording."""
    page_zoom: float = 1.0
    """Draw every page this many times larger in a viewport this many times larger: same layout,
    sharper pixels, so a recording stays readable at full size."""
    record_video_dir: Path | None = None
    """When set, Playwright records one video of each attempt's page into this folder."""

    @classmethod
    def from_env(cls) -> BrowserOptions:
        video_dir = os.environ.get("EXAM_BOT_RECORD_VIDEO_DIR")
        return cls(
            headless=os.environ.get("EXAM_BOT_HEADED", "") == "",
            channel=os.environ.get("EXAM_BOT_BROWSER_CHANNEL") or None,
            slow_mo_ms=int(os.environ.get("EXAM_BOT_SLOW_MO_MS", "0")),
            page_zoom=float(os.environ.get("EXAM_BOT_PAGE_ZOOM", "1")),
            record_video_dir=Path(video_dir) if video_dir else None,
        )
