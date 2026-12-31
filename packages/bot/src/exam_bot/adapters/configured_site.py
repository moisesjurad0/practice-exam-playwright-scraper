"""``ExamSite`` adapter that drives any practice-exam site described by a ``SiteConfig``.

It knows how a practice exam is taken, never where or how one site draws it: the address, every
selector and the navigation options come from the configuration (see ``site_config.py``). The
invented sample site shipped with this repository is just one configuration of it
(``sample_site/site.toml``).

The walk it performs: open the exam address, click the configured start steps, then for each
question read it and its options, select the chosen ones and click next (or finish, and confirm);
when the results appear, read the feedback entry by entry.

Use it only on sites whose owner allows automated access. A selector that matches nothing is
reported as a ``SiteError`` naming the configuration key; nothing here hides the bot or works
around a site's limits.
"""

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Locator, Page, sync_playwright
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from exam_bot.adapters.site_config import SiteConfig
from exam_bot.application.ports import AttemptSession, ExamNotFoundError, SiteError
from exam_bot.browser import BrowserOptions
from exam_bot.domain import (
    ExamNumber,
    ExamQuestion,
    GradedQuestion,
    QuestionKind,
    Selection,
    Verdict,
)

type StepObserver = Callable[[str, Page], None]
"""Called with a step name (``opened``, ``question``, ``selected``, ``graded``) and the live
page. Used to record demos; the adapter works without it."""

_POLL_SECONDS = 0.05


def _clean(text: str) -> str:
    return " ".join(text.replace("\xa0", " ").split())


class _Walk:
    """The page, the configuration and the small reads and waits every step shares."""

    def __init__(self, page: Page, config: SiteConfig) -> None:
        self.page = page
        self.config = config

    @contextmanager
    def reporting(self, key: str, selector: str) -> Iterator[None]:
        """Turn a browser failure into a ``SiteError`` that names the configuration key."""
        try:
            yield
        except PlaywrightTimeoutError as error:
            msg = (
                f"{key}: {selector!r} matched nothing usable within {self.config.timeout_ms} ms"
                f" (page: {self.page.url})"
            )
            raise SiteError(msg) from error
        except PlaywrightError as error:
            first_line = str(error).strip().splitlines()[0] if str(error).strip() else "error"
            msg = f"{key}: selector {selector!r} could not be used ({first_line})"
            raise SiteError(msg) from error

    def locator(self, selector: str) -> Locator:
        return self.page.locator(selector).first

    def wait_visible(self, key: str, selector: str) -> Locator:
        found = self.locator(selector)
        with self.reporting(key, selector):
            found.wait_for(state="visible", timeout=self.config.timeout_ms)
        return found

    def click(self, key: str, selector: str) -> None:
        with self.reporting(key, selector):
            self.locator(selector).click(timeout=self.config.timeout_ms)

    def is_visible(self, key: str, selector: str) -> bool:
        with self.reporting(key, selector):
            return self.locator(selector).is_visible()

    def text_of(self, key: str, parent: Locator | Page, selector: str) -> str:
        with self.reporting(key, selector):
            found = parent.locator(selector).first
            found.wait_for(state="attached", timeout=self.config.timeout_ms)
            return self.normalise(found.inner_text())

    def marks(self, key: str, element: Locator, selector: str) -> bool:
        """Whether the marker matches the element itself or something inside it."""
        with self.reporting(key, selector):
            return bool(
                element.evaluate(
                    "(el, s) => el.matches(s) || el.querySelector(s) !== null", selector
                )
            )

    def normalise(self, text: str) -> str:
        text = _clean(text)
        for prefix in self.config.text.strip_prefixes:
            cleaned = _clean(prefix)
            if cleaned and text.startswith(cleaned):
                return text[len(cleaned) :].lstrip()
        return text


class _Session:
    def __init__(self, walk: _Walk, notify: StepObserver) -> None:
        self._walk = walk
        self._notify = notify
        self._config = walk.config

    @property
    def page(self) -> Page:
        return self._walk.page

    def next_question(self) -> ExamQuestion | None:
        walk, questions = self._walk, self._config.questions
        either = walk.page.locator(questions.text).or_(
            walk.page.locator(self._config.results_ready)
        )
        shown = either.filter(visible=True).first
        both = f"{questions.text} | {self._config.results_ready}"
        with walk.reporting("questions.text / results.ready", both):
            shown.wait_for(state="visible", timeout=self._config.timeout_ms)
        if walk.is_visible("results.ready", self._config.results_ready):
            return None
        self._notify("question", walk.page)
        text = walk.text_of("questions.text", walk.page, questions.text)
        options = self._options()
        texts = tuple(self._option_text(option) for option in options)
        return ExamQuestion(text=text, kind=self._kind(options, texts), options=texts)

    def _options(self) -> list[Locator]:
        walk, selector = self._walk, self._config.questions.option
        with walk.reporting("questions.option", selector):
            walk.page.locator(selector).first.wait_for(
                state="visible", timeout=self._config.timeout_ms
            )
            found = walk.page.locator(selector)
            return [found.nth(i) for i in range(found.count())]

    def _option_text(self, option: Locator) -> str:
        selector = self._config.questions.option_text
        if selector is None:
            return self._walk.normalise(option.inner_text())
        return self._walk.text_of("questions.option_text", option, selector)

    def _control(self, option: Locator) -> Locator | None:
        selector = self._config.questions.option_control
        return None if selector is None else option.locator(selector).first

    def _kind(self, options: list[Locator], texts: tuple[str, ...]) -> QuestionKind:
        rule = self._config.questions.kind
        walk = self._walk
        if rule.source == "attribute":
            if rule.selector is None or rule.attribute is None:
                msg = "questions.kind: the attribute source needs a selector and an attribute"
                raise SiteError(msg)
            with walk.reporting("questions.kind", rule.selector):
                raw = walk.locator(rule.selector).get_attribute(
                    rule.attribute, timeout=self._config.timeout_ms
                )
            if raw is None:
                msg = f"questions.kind: {rule.selector!r} has no attribute {rule.attribute!r}"
                raise SiteError(msg)
            value = rule.value_map.get(raw, raw)
            try:
                return QuestionKind(value)
            except ValueError:
                valid = ", ".join(k.value for k in QuestionKind)
                msg = (
                    f"questions.kind: the site says {raw!r}, which is not one of {valid}; "
                    "map it in questions.kind.values"
                )
                raise SiteError(msg) from None
        control = self._control(options[0]) or options[0].locator("input").first
        with walk.reporting(
            "questions.option_control", self._config.questions.option_control or "input"
        ):
            control_type = control.get_attribute("type", timeout=self._config.timeout_ms)
        if control_type == "checkbox":
            return QuestionKind.CHECK
        if control_type == "radio":
            if rule.boolean_options and set(texts) == set(rule.boolean_options):
                return QuestionKind.RADIO_BOOL
            return QuestionKind.RADIO
        msg = f"questions.kind: an option control of type {control_type!r} is not radio or checkbox"
        raise SiteError(msg)

    def answer(self, selection: Selection) -> None:
        walk, navigation = self._walk, self._config.navigation
        current = walk.text_of("questions.text", walk.page, self._config.questions.text)
        for option in self._options():
            if self._option_text(option) not in selection.options:
                continue
            control = self._control(option)
            with walk.reporting(
                "questions.option_control", self._config.questions.option_control or ""
            ):
                if control is None:
                    option.click(timeout=self._config.timeout_ms)
                else:
                    control.check(timeout=self._config.timeout_ms)
        self._notify("selected", walk.page)
        use_finish = navigation.finish is not None and walk.is_visible(
            "navigation.finish", navigation.finish
        )
        if navigation.finish is not None and use_finish:
            walk.click("navigation.finish", navigation.finish)
        else:
            walk.click("navigation.next", navigation.next)
        self._wait_for_what_follows(current)

    def _wait_for_what_follows(self, previous_text: str) -> None:
        """Wait until the site shows the next question, the finish confirmation or the results."""
        walk, config = self._walk, self._config
        confirm = config.navigation.finish_confirm
        deadline = time.monotonic() + config.timeout_ms / 1000
        while True:
            if walk.is_visible("results.ready", config.results_ready):
                return
            if confirm is not None and walk.is_visible("navigation.finish_confirm", confirm):
                walk.click("navigation.finish_confirm", confirm)
                walk.wait_visible("results.ready", config.results_ready)
                return
            text = walk.locator(config.questions.text)
            if not text.is_visible() or walk.normalise(text.inner_text()) != previous_text:
                return
            if time.monotonic() > deadline:
                msg = (
                    f"navigation.next: the page did not change within {config.timeout_ms} ms "
                    f"after clicking {config.navigation.next!r} (page: {walk.page.url})"
                )
                raise SiteError(msg)
            walk.page.wait_for_timeout(_POLL_SECONDS * 1000)

    def grade(self) -> list[GradedQuestion]:
        walk, feedback = self._walk, self._config.feedback
        walk.wait_visible("results.ready", self._config.results_ready)
        self._notify("graded", walk.page)
        with walk.reporting("feedback.entry", feedback.entry):
            entries = walk.page.locator(feedback.entry)
            entries.first.wait_for(state="attached", timeout=self._config.timeout_ms)
            items = [entries.nth(i) for i in range(entries.count())]
        graded = []
        for entry in items:
            verdicts = []
            with walk.reporting("feedback.option", feedback.option):
                lines = entry.locator(feedback.option)
                options = [lines.nth(j) for j in range(lines.count())]
            for line in options:
                option = walk.text_of("feedback.option_text", line, feedback.option_text)
                if walk.marks("feedback.option_correct", line, feedback.option_correct):
                    verdicts.append(Verdict(option=option, is_correct=True))
                elif walk.marks("feedback.option_wrong", line, feedback.option_wrong):
                    verdicts.append(Verdict(option=option, is_correct=False))
            graded.append(
                GradedQuestion(
                    question=walk.text_of("feedback.question", entry, feedback.question),
                    verdicts=tuple(verdicts),
                    is_correct=walk.marks("feedback.entry_correct", entry, feedback.entry_correct),
                )
            )
        return graded


def page_options(viewport: tuple[int, int] | None, options: BrowserOptions) -> dict[str, Any]:
    """What ``Browser.new_page`` needs: the viewport and, when recording, the video folder and size.

    The video is exactly as large as the viewport, so zooming the page makes it sharper.
    """
    result: dict[str, Any] = {}
    if viewport is not None:
        size = {
            "width": round(viewport[0] * options.page_zoom),
            "height": round(viewport[1] * options.page_zoom),
        }
        result["viewport"] = size
        if options.record_video_dir is not None:
            result["record_video_size"] = size
    if options.record_video_dir is not None:
        result["record_video_dir"] = str(options.record_video_dir)
    return result


def _finish_recording(page: Page) -> None:
    """Close the page and wait until its video is completely written, so it is never cut short."""
    video = page.video
    page.close()
    if video is not None:
        finished = Path(str(video.path()) + ".finished")
        video.save_as(finished)  # waits for the recorder to flush the file
        finished.replace(video.path())


def _zoom_script(zoom: float) -> str:
    return (
        "document.addEventListener('DOMContentLoaded', () => {"
        f"document.documentElement.style.zoom = '{zoom:g}'; }});"
    )


class ConfiguredSiteAdapter:
    """Takes attempts on the site that ``config`` describes."""

    def __init__(
        self,
        config: SiteConfig,
        base_url: str | None = None,
        options: BrowserOptions | None = None,
        on_step: StepObserver | None = None,
    ) -> None:
        self._config = config
        self._base_url = base_url
        self._options = options or BrowserOptions()
        self._notify: StepObserver = on_step or (lambda _step, _page: None)

    @contextmanager
    def open_attempt(self, exam: ExamNumber) -> Iterator[AttemptSession]:
        address = self._config.exam_address(exam, self._base_url)  # fails before any browser
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=self._options.headless,
                channel=self._options.channel,
                slow_mo=self._options.slow_mo_ms,
            )
            session: _Session | None = None
            try:
                session = self._begin(browser, address, exam)
                yield session
            finally:
                if session is not None and self._options.record_video_dir is not None:
                    _finish_recording(session.page)
                browser.close()

    def _begin(self, browser: Browser, address: str, exam: ExamNumber) -> _Session:
        config = self._config
        page = browser.new_page(**page_options(config.viewport, self._options))
        if self._options.page_zoom != 1:
            page.add_init_script(_zoom_script(self._options.page_zoom))
        page.set_default_timeout(config.timeout_ms)
        walk = _Walk(page, config)
        with walk.reporting("site.exam_url", address):
            page.goto(address)
        self._check_the_exam_exists(walk, exam)
        for position, selector in enumerate(config.start_steps):
            walk.click(f"start.steps[{position}]", selector)
        self._notify("opened", page)
        return _Session(walk, self._notify)

    def _check_the_exam_exists(self, walk: _Walk, exam: ExamNumber) -> None:
        marker = self._config.not_found
        if marker is None:
            return
        if self._config.start_steps:
            key, first = "start.steps[0]", self._config.start_steps[0]
        else:
            key, first = "questions.text", self._config.questions.text
        either = walk.page.locator(first).or_(walk.page.locator(marker)).filter(visible=True).first
        with walk.reporting(f"{key} / site.not_found", f"{first} | {marker}"):
            either.wait_for(state="visible", timeout=self._config.timeout_ms)
        if walk.is_visible("site.not_found", marker):
            msg = f"the site has no exam {int(exam)}"
            raise ExamNotFoundError(msg)
