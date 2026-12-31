"""ffmpeg command lines for the showcase video, built as plain lists (nothing here runs them)."""

import re
from collections.abc import Hashable
from pathlib import Path

from showcase_video.cutlist import Cut, GifSettings

_DURATION = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")


def frames_command(
    ffmpeg: str, video: Path, cut: Cut, settings: GifSettings, pattern: Path
) -> list[str]:
    """Extract one cut as numbered PNG frames at the GIF's rate and width, speed applied."""
    length = round(cut.end - cut.start, 3)
    graph = f"setpts=PTS/{cut.speed},fps={settings.fps},scale={settings.width}:-2:flags=lanczos"
    return [
        ffmpeg, "-v", "error", "-y",
        "-ss", str(cut.start), "-t", str(length), "-i", str(video),
        "-vf", graph,
        str(pattern),
    ]  # fmt: skip


def contact_sheet_command(ffmpeg: str, video: Path, pattern: Path) -> list[str]:
    """One small frame per second: enough to read the times a cut list needs."""
    return [
        ffmpeg, "-v", "error", "-y", "-i", str(video),
        "-vf", "fps=1,scale=480:-2", str(pattern),
    ]  # fmt: skip


def palette_command(ffmpeg: str, frame_list: Path, settings: GifSettings, out: Path) -> list[str]:
    """First pass: one palette made from every frame of this GIF (keeps no frames in memory)."""
    return [
        ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(frame_list),
        "-vf", f"palettegen=max_colors={settings.colors}:stats_mode=full",
        "-frames:v", "1", str(out),
    ]  # fmt: skip


def gif_command(ffmpeg: str, frame_list: Path, palette: Path, out: Path) -> list[str]:
    """Second pass: encode the frames with the palette made for them."""
    return [
        ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(frame_list),
        "-i", str(palette),
        "-lavfi", "paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
        "-fps_mode", "vfr", "-loop", "0", str(out),
    ]  # fmt: skip


def webm_command(ffmpeg: str, video_list: Path, out: Path) -> list[str]:
    """Join the per-attempt recordings into one VP9 video, at the size they were recorded."""
    return [
        ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(video_list),
        "-c:v", "libvpx-vp9", "-crf", "24", "-b:v", "0", "-an", str(out),
    ]  # fmt: skip


def mp4_command(ffmpeg: str, webm: Path, out: Path) -> list[str]:
    """The same video as H.264, which every Windows player and phone opens."""
    return [
        ffmpeg, "-v", "error", "-y", "-i", str(webm),
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-an", str(out),
    ]  # fmt: skip


def concat_list(entries: list[tuple[Path, float]]) -> str:
    """An ffmpeg concat-demuxer list: each file with how long it shows (the last is repeated,
    because the demuxer ignores the duration of the final entry)."""
    lines: list[str] = []
    for path, seconds in entries:
        lines += [_file_line(path), f"duration {seconds}"]
    if entries:
        lines.append(_file_line(entries[-1][0]))
    return "\n".join(lines) + "\n"


def _file_line(path: Path) -> str:
    return "file '" + path.as_posix().replace("'", "'\\''") + "'"


def collapse_repeats[K: Hashable](frames: list[tuple[K, float]]) -> list[tuple[K, float]]:
    """Merge consecutive frames with the same key, adding their durations."""
    merged: list[tuple[K, float]] = []
    for key, seconds in frames:
        if merged and merged[-1][0] == key:
            merged[-1] = (key, merged[-1][1] + seconds)
        else:
            merged.append((key, seconds))
    return merged


def parse_duration(stderr: str) -> float:
    match = _DURATION.search(stderr)
    if match is None:
        msg = "ffmpeg printed no duration for this file"
        raise ValueError(msg)
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def video_list(videos: list[Path]) -> str:
    """A concat-demuxer list of whole videos, each played in full once."""
    return "".join(_file_line(video) + "\n" for video in videos)


_SIZE = re.compile(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})")


def parse_size(stderr: str) -> tuple[int, int]:
    match = _SIZE.search(stderr)
    if match is None:
        msg = "ffmpeg printed no video size for this file"
        raise ValueError(msg)
    return int(match.group(1)), int(match.group(2))
