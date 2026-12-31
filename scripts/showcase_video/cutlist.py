"""The cut list: which parts of the recorded video become the GIF, how fast, with which caption.

A cut list is a TOML file. ``[gif]`` sets the output; each ``[[scene]]`` is either a *cut* of the
video (``start``, ``end`` in seconds, optional ``speed`` and ``caption``) or a *card* (``card`` is
its title, ``lines`` its text, ``hold`` its seconds). Scenes play in file order.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MIN_WIDTH, MAX_WIDTH = 320, 2400
MIN_FPS, MAX_FPS = 1, 30
MIN_COLORS, MAX_COLORS = 2, 256
MIN_SPEED, MAX_SPEED = 0.1, 16.0

_CUT_KEYS = {"start", "end", "speed", "caption"}
_CARD_KEYS = {"card", "lines", "hold"}


class CutListError(ValueError):
    """The cut list cannot be used; the message says where and why."""


@dataclass(frozen=True, slots=True)
class GifSettings:
    width: int
    fps: int
    colors: int = 256


@dataclass(frozen=True, slots=True)
class Cut:
    start: float
    end: float
    speed: float
    caption: str

    @property
    def seconds(self) -> float:
        """How long the cut plays in the GIF."""
        return (self.end - self.start) / self.speed


@dataclass(frozen=True, slots=True)
class Card:
    title: str
    lines: tuple[str, ...]
    hold: float

    @property
    def seconds(self) -> float:
        return self.hold


Scene = Cut | Card


@dataclass(frozen=True, slots=True)
class CutList:
    settings: GifSettings
    scenes: list[Scene]


def gif_seconds(scenes: list[Scene]) -> float:
    return sum(scene.seconds for scene in scenes)


def load_cutlist(path: Path, video_seconds: float | None = None) -> CutList:
    return parse_cutlist(path.read_text(encoding="utf-8"), video_seconds)


def parse_cutlist(text: str, video_seconds: float | None) -> CutList:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        msg = f"the cut list is not valid TOML: {error}"
        raise CutListError(msg) from error
    settings = _settings(data.get("gif", {}))
    raw_scenes = data.get("scene", [])
    if not raw_scenes:
        msg = "the cut list has no scenes: add at least one [[scene]]"
        raise CutListError(msg)
    scenes: list[Scene] = []
    for number, raw in enumerate(raw_scenes, start=1):
        try:
            scenes.append(_scene(raw, video_seconds))
        except CutListError as error:
            msg = f"scene {number}: {error}"
            raise CutListError(msg) from error
    return CutList(settings, scenes)


def _settings(raw: dict[str, Any]) -> GifSettings:
    if "width" not in raw or "fps" not in raw:
        msg = "[gif] needs width and fps"
        raise CutListError(msg)
    unknown = set(raw) - {"width", "fps", "colors"}
    if unknown:
        msg = f"[gif] has unknown key {sorted(unknown)}"
        raise CutListError(msg)
    width, fps, colors = int(raw["width"]), int(raw["fps"]), int(raw.get("colors", 256))
    for name, value, low, high in (
        ("width", width, MIN_WIDTH, MAX_WIDTH),
        ("fps", fps, MIN_FPS, MAX_FPS),
        ("colors", colors, MIN_COLORS, MAX_COLORS),
    ):
        if not low <= value <= high:
            msg = f"[gif] {name} must be between {low} and {high}, not {value}"
            raise CutListError(msg)
    return GifSettings(width=width, fps=fps, colors=colors)


def _scene(raw: dict[str, Any], video_seconds: float | None) -> Scene:
    is_card = "card" in raw
    has_times = "start" in raw or "end" in raw
    if is_card and has_times:
        msg = "a scene is either a cut or a card, not both"
        raise CutListError(msg)
    unknown = set(raw) - (_CARD_KEYS if is_card else _CUT_KEYS)
    if unknown:
        msg = f"unknown key {sorted(unknown)}"
        raise CutListError(msg)
    return _card(raw) if is_card else _cut(raw, video_seconds)


def _card(raw: dict[str, Any]) -> Card:
    if "hold" not in raw:
        msg = "a card needs hold (seconds)"
        raise CutListError(msg)
    hold = float(raw["hold"])
    if hold <= 0:
        msg = f"hold must be positive, not {hold}"
        raise CutListError(msg)
    return Card(title=str(raw["card"]), lines=tuple(map(str, raw.get("lines", ()))), hold=hold)


def _cut(raw: dict[str, Any], video_seconds: float | None) -> Cut:
    if "start" not in raw or "end" not in raw:
        msg = "needs start and end, or card"
        raise CutListError(msg)
    start, end, speed = float(raw["start"]), float(raw["end"]), float(raw.get("speed", 1.0))
    if start < 0:
        msg = f"start must not be negative, not {start}"
        raise CutListError(msg)
    if end <= start:
        msg = f"end must be after start ({start} to {end})"
        raise CutListError(msg)
    if not MIN_SPEED <= speed <= MAX_SPEED:
        msg = f"speed must be between {MIN_SPEED} and {MAX_SPEED}, not {speed}"
        raise CutListError(msg)
    if video_seconds is not None and end > video_seconds:
        msg = f"ends at {end} s but the video lasts {video_seconds} s"
        raise CutListError(msg)
    return Cut(start=start, end=end, speed=speed, caption=str(raw.get("caption", "")))
