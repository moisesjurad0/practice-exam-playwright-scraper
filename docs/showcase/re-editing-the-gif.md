# Re-editing the README GIF

The GIF (`docs/media/demo.gif`) is derived from one uncut video of the bot taking the invented
sample exam twice. The video is the source: change the GIF as often as you like without recording
again.

| Thing | Where | In git? |
| --- | --- | --- |
| Original video, both attempts, 1520 x 1280 | `recordings/latest/master.webm` and `master.mp4` (this repository's `recordings/` folder, git-ignored), copied to `../videos/exam-bot/` | no |
| Real numbers of that run (scores, answers stored) | `run.json`, next to the video | no |
| What goes into the GIF | `docs/showcase/cutlist.toml` | yes |
| The GIF | `docs/media/demo.gif` | yes |

## Record the video again

```bash
uv run python scripts/record_video.py --copy-to ../videos/exam-bot
```

It starts the sample site and the Questions API on 127.0.0.1, drives a real Chrome (set
`EXAM_BOT_BROWSER_CHANNEL` for another browser) with Playwright's own video recording
(`record_video_dir`), slowed down so a person can follow it, and joins the two attempts into
`master.webm` (VP9) and `master.mp4` (H.264). The page is drawn at zoom 2 (`EXAM_BOT_PAGE_ZOOM`) in
a 1520 x 1280 viewport: the same layout as 760 x 640, with sharper pixels. It waits while less than
1 GB of memory is free.

The encoder is the ffmpeg binary of the `imageio-ffmpeg` package (dev dependency group, pinned in
`uv.lock`); nothing is installed on the system. Playwright's own recorder needs its small ffmpeg,
installed once with `uv run playwright install ffmpeg`.

## Build the GIF again

```bash
uv run python scripts/build_gif.py
```

1. Find the times: `uv run python scripts/build_gif.py --contact-sheet` writes one small frame per
   second to `recordings/latest/contact/` (frame N is second N-1).
2. Edit `docs/showcase/cutlist.toml`. A `[[scene]]` is a **cut** (`start`, `end`, optional `speed`
   from 0.1 to 16, optional `caption`) or a **card** (`card` title, `lines`, `hold` seconds). Scenes
   play in file order. Cards may use `{a1_percent}`, `{a1_correct}`, `{a1_total}`, `{a1_new}` (and
   `a2_`), `{stored}` and `{stored_correct}`: they come from `run.json`, never from the file. `[gif]`
   sets `width`, `fps` and `colors`.
3. Run the command. It checks the list first (a cut past the end of the video, a speed of 0, an
   unknown key all stop it with the scene number), prints the size, then writes the GIF with one
   palette made for it. Frames that do not change are merged, so lowering `fps` costs smoothness
   only; reduce it before reducing `width`. Keep the GIF under 10 MB (GitHub's limit for inline
   images).

## Cloud scenes, later

The cut list has a commented place for them. When a Terraform plan and apply, the AWS console and
the destroy have really been recorded, they will be a second video and a `source` key on a cut.
Until then nothing in the GIF pretends otherwise; the plan is `end-to-end-video.md`, which also lists
what must never be on screen.

## Before it leaves your machine

Look at frames of the video and of the GIF at 100 %: first, first result, learning, second result.
The recording contains only the invented sample site on 127.0.0.1: no names, paths, addresses or
tokens. Check again after any change to the recorder.
