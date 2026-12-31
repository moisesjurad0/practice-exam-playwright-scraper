"""Build the README GIF from the recorded master video and the cut list.

    uv run python scripts/build_gif.py                  # cutlist.toml -> docs/media/demo.gif
    uv run python scripts/build_gif.py --contact-sheet  # 1 small frame per second

Edit ``docs/showcase/cutlist.toml`` and run it again: the video is never changed. See
``docs/showcase/re-editing-the-gif.md``.
"""

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from showcase_video.cards import fill_card, run_values
from showcase_video.cutlist import Card, Cut, GifSettings, gif_seconds, load_cutlist
from showcase_video.ffmpeg import (
    collapse_repeats,
    concat_list,
    contact_sheet_command,
    frames_command,
    gif_command,
    palette_command,
    parse_duration,
    parse_size,
)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_VIDEO = ROOT / "recordings" / "latest" / "master.webm"
DEFAULT_CUTLIST = ROOT / "docs" / "showcase" / "cutlist.toml"
DEFAULT_OUT = ROOT / "docs" / "media" / "demo.gif"
BG, FG, ACCENT = (24, 24, 28), (240, 238, 232), (127, 176, 255)


def _font(names: tuple[str, ...], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _wrap(text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, width: int) -> list[str]:
    lines: list[str] = []
    line = ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if font.getlength(trial) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return [*lines, line] if line else lines


def caption_frame(
    frame: Image.Image, caption: str, bar: int, font: ImageFont.FreeTypeFont
) -> Image.Image:
    canvas = Image.new("RGB", (frame.width, frame.height + bar), BG)
    canvas.paste(frame, (0, 0))
    lines = _wrap(caption, font, frame.width - 48)[:2]
    draw = ImageDraw.Draw(canvas)
    y = frame.height + (bar - len(lines) * (font.size + 8)) // 2
    for line in lines:
        draw.text((24, y), line, font=font, fill=FG)
        y += font.size + 8
    return canvas


def card_frame(card: Card, size: tuple[int, int], scale: float) -> Image.Image:
    title_font = _font(("segoeuib.ttf", "DejaVuSans-Bold.ttf"), round(54 * scale))
    body_font = _font(("segoeui.ttf", "DejaVuSans.ttf"), round(34 * scale))
    canvas = Image.new("RGB", size, BG)
    draw = ImageDraw.Draw(canvas)
    x, y = round(64 * scale), size[1] // 4
    draw.text((x, y), card.title, font=title_font, fill=ACCENT)
    y += round(110 * scale)
    for line in card.lines:
        for part in _wrap(line, body_font, size[0] - 2 * x):
            draw.text((x, y), part, font=body_font, fill=FG)
            y += round(52 * scale)
        y += round(10 * scale)
    return canvas


def _run(command: list[str]) -> str:
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        msg = f"ffmpeg failed ({done.returncode}):\n{done.stderr[-1500:]}"
        raise SystemExit(msg)
    return done.stderr


def probe(ffmpeg: str, video: Path) -> tuple[float, tuple[int, int]]:
    stderr = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(video)], capture_output=True, text=True
    ).stderr
    return parse_duration(stderr), parse_size(stderr)


def build(video: Path, cutlist_path: Path, out: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    seconds, (video_w, video_h) = probe(ffmpeg, video)
    cutlist = load_cutlist(cutlist_path, video_seconds=seconds)
    settings: GifSettings = cutlist.settings
    run_file = video.parent / "run.json"
    values = run_values(json.loads(run_file.read_text("utf-8"))) if run_file.exists() else {}
    scale = settings.width / 1200
    frame_size = (settings.width, round(settings.width * video_h / video_w) // 2 * 2)
    bar = round(100 * scale)
    caption_font = _font(("segoeui.ttf", "DejaVuSans.ttf"), round(34 * scale))
    size = (frame_size[0], frame_size[1] + bar)
    step = 1 / settings.fps
    frames: list[tuple[str, float]] = []
    images: dict[str, Image.Image] = {}

    with tempfile.TemporaryDirectory(prefix="gif-") as scratch_name:
        scratch = Path(scratch_name)
        for number, scene in enumerate(cutlist.scenes, start=1):
            if isinstance(scene, Card):
                image = card_frame(fill_card(scene, values), size, scale)
                key = hashlib.sha1(image.tobytes()).hexdigest()
                images[key] = image
                frames.append((key, scene.hold))
                continue
            assert isinstance(scene, Cut)
            folder = scratch / f"scene{number}"
            folder.mkdir()
            _run(frames_command(ffmpeg, video, scene, settings, folder / "%05d.png"))
            for png in sorted(folder.glob("*.png")):
                with Image.open(png) as raw:
                    image = caption_frame(raw.convert("RGB"), scene.caption, bar, caption_font)
                key = hashlib.sha1(image.tobytes()).hexdigest()
                images.setdefault(key, image)
                frames.append((key, step))
        merged = collapse_repeats(frames)
        entries: list[tuple[Path, float]] = []
        for key, hold in merged:
            path = scratch / f"unique_{len(entries):05d}.png"
            images[key].save(path)
            entries.append((path, round(hold, 3)))
        listing = scratch / "frames.txt"
        listing.write_text(concat_list(entries), encoding="utf-8")
        out.parent.mkdir(parents=True, exist_ok=True)
        palette = scratch / "palette.png"
        _run(palette_command(ffmpeg, listing, settings, palette))
        _run(gif_command(ffmpeg, listing, palette, out))
    print(
        f"{out}: {size[0]}x{size[1]}, {out.stat().st_size / 1024 / 1024:.2f} MiB, "
        f"{len(entries)} distinct frames of {len(frames)}, "
        f"plays {gif_seconds(cutlist.scenes):.1f} s"
    )


def contact_sheet(video: Path, folder: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    folder.mkdir(parents=True, exist_ok=True)
    _run(contact_sheet_command(ffmpeg, video, folder / "%04d.png"))
    print(f"{folder}: frame N is second N-1 of {video.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--video", type=Path, default=DEFAULT_VIDEO)
    parser.add_argument("--cutlist", type=Path, default=DEFAULT_CUTLIST)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--contact-sheet", action="store_true", help="write 1 frame per second")
    args = parser.parse_args()
    if args.contact_sheet:
        contact_sheet(args.video, args.video.parent / "contact")
    else:
        build(args.video, args.cutlist, args.out)


if __name__ == "__main__":
    main()
