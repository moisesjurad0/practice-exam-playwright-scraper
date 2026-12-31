"""Command line: ``exam-bot run`` learns one exam, ``exam-bot serve`` starts the bot API."""

import argparse
import os
import sys
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path

import uvicorn

from exam_bot.api import create_app
from exam_bot.application import LearningReport
from exam_bot.application.ports import ExamNotFoundError, SiteError
from exam_bot.browser import BrowserOptions
from exam_bot.domain import ExamNumber
from exam_bot.plugins import (
    GUESSERS,
    SITES,
    STORES,
    STRATEGIES,
    ConfigError,
    Settings,
    learn_exam_from,
)
from exam_bot.sample_server import serve_sample_site


def _exam(value: str) -> ExamNumber:
    try:
        return ExamNumber(int(value))
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="exam-bot", description="Learn a practice exam.")
    commands = parser.add_subparsers(dest="command", required=True)

    def add_common(command: argparse.ArgumentParser) -> None:
        command.add_argument(
            "--site",
            choices=list(SITES),
            default="sample",
            help="sample: the invented sample site; configured: a site described by --site-config"
            " (you need permission to automate it); simulated: pure Python, no browser",
        )
        command.add_argument(
            "--store",
            choices=list(STORES),
            default=os.environ.get("EXAM_BOT_STORE", "memory"),
            help="where answers are kept; default: $EXAM_BOT_STORE or memory",
        )
        command.add_argument("--strategy", choices=list(STRATEGIES), default="learning")
        command.add_argument("--guesser", choices=list(GUESSERS), default="first")
        command.add_argument("--seed", type=int, default=0, help="seed of the random guesser")
        command.add_argument("--attempts", type=int, default=5, help="attempt limit")
        command.add_argument(
            "--site-url",
            help="base URL of the exam site (the sample site, or {base_url} in a site config)",
        )
        command.add_argument(
            "--site-config",
            type=Path,
            help="TOML file describing the site (with --site configured)",
        )
        command.add_argument(
            "--serve-sample", action="store_true", help="serve the invented sample site locally"
        )
        command.add_argument(
            "--api-url",
            default=os.environ.get("EXAM_BOT_API_URL"),
            help="Questions API base URL (with --store http); default: $EXAM_BOT_API_URL",
        )
        command.add_argument("--store-path", type=Path, help="JSON file (with --store file)")
        command.add_argument("--headed", action="store_true", help="show the browser window")
        command.add_argument("--slow-mo", type=int, default=0, help="ms between browser actions")
        command.add_argument("--channel", help="use an installed browser, e.g. chrome")

    run = commands.add_parser("run", help="take attempts until the exam is mastered, then exit")
    run.add_argument("--exam", type=_exam, default=ExamNumber(1))
    add_common(run)

    serve = commands.add_parser("serve", help="start the bot API (GET /ok, POST /run/{exam})")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8080)
    add_common(serve)
    return parser


def _print(report: LearningReport, exam: ExamNumber) -> int:
    for a in report.attempts:
        print(
            f"attempt {a.number}: {a.score.correct}/{a.score.total} ({a.score.percent}%)"
            f" - {a.new_facts} new answers stored"
        )
    n = len(report.attempts)
    if report.mastered:
        print(f"mastered exam {exam} in {n} attempt{'s' if n != 1 else ''}")
        return 0
    print(f"not mastered after {n} attempts")
    return 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.site == "sample" and not (args.site_url or args.serve_sample):
        parser.error("the sample site needs --site-url or --serve-sample")
    if args.site == "configured" and not args.site_config:
        parser.error("the configured site needs --site-config (a TOML file describing the site)")

    with ExitStack() as stack:
        site_url = args.site_url
        if args.site in ("sample", "configured") and args.serve_sample and not site_url:
            site_url = stack.enter_context(serve_sample_site())
        settings = Settings(
            site=args.site,
            store=args.store,
            strategy=args.strategy,
            guesser=args.guesser,
            seed=args.seed,
            max_attempts=args.attempts,
            site_url=site_url,
            site_config=args.site_config,
            api_url=args.api_url,
            api_key=os.environ.get("QUESTIONS_API_KEY"),
            store_path=args.store_path,
            browser=BrowserOptions(
                headless=not args.headed and not os.environ.get("EXAM_BOT_HEADED"),
                channel=args.channel or os.environ.get("EXAM_BOT_BROWSER_CHANNEL") or None,
                slow_mo_ms=args.slow_mo,
            ),
        )
        try:
            learn = learn_exam_from(settings)
        except ConfigError as error:
            parser.error(str(error))
        if args.command == "run":
            try:
                return _print(learn(args.exam), args.exam)
            except (SiteError, ExamNotFoundError) as error:
                print(f"error: {error}", file=sys.stderr)
                return 1
        uvicorn.run(create_app(learn), host=args.host, port=args.port)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
