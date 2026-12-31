"""How one practice-exam site is laid out, read from a file and validated before any browser starts.

The configured-site connector (``configured_site.py``) knows nothing about any site: every
address, selector and navigation option comes from a ``SiteConfig``. A mistake in the file (a
missing key, a misspelled key, a wrong type) is reported with the dotted path of the key, so the
author fixes the file instead of reading a browser trace.
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from string import Formatter
from typing import Final
from urllib.parse import urlsplit

from exam_bot.domain import ExamNumber, QuestionKind

KIND_SOURCES: Final = ("attribute", "input")
DEFAULT_TIMEOUT_MS: Final = 10_000
_PLACEHOLDERS: Final = frozenset({"base_url", "exam"})


class SiteConfigError(ValueError):
    """The site configuration is missing, unreadable or invalid."""


@dataclass(frozen=True, slots=True)
class KindRule:
    """How the kind of a question (one answer, several answers, true or false) is found."""

    source: str
    selector: str | None = None
    attribute: str | None = None
    value_map: Mapping[str, QuestionKind] = field(default_factory=dict)
    boolean_options: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class TextRules:
    strip_prefixes: tuple[str, ...] = ()
    """Fixed prefixes the site puts before some question texts, removed before the text is used."""


@dataclass(frozen=True, slots=True)
class QuestionSelectors:
    text: str
    option: str
    kind: KindRule
    option_text: str | None = None
    option_control: str | None = None


@dataclass(frozen=True, slots=True)
class NavigationSelectors:
    next: str
    finish: str | None = None
    finish_confirm: str | None = None


@dataclass(frozen=True, slots=True)
class FeedbackSelectors:
    entry: str
    question: str
    option: str
    option_text: str
    option_correct: str
    option_wrong: str
    entry_correct: str


@dataclass(frozen=True, slots=True)
class SiteConfig:
    name: str
    exam_url: str
    questions: QuestionSelectors
    navigation: NavigationSelectors
    results_ready: str
    feedback: FeedbackSelectors
    base_url: str | None = None
    timeout_ms: int = DEFAULT_TIMEOUT_MS
    not_found: str | None = None
    viewport: tuple[int, int] | None = None
    start_steps: tuple[str, ...] = ()
    text: TextRules = TextRules()

    def exam_address(self, exam: ExamNumber, base_url: str | None) -> str:
        """The address of one exam. A ``base_url`` given here wins over the one in the file."""
        base = base_url if base_url is not None else self.base_url
        if "{base_url}" in self.exam_url and not base:
            msg = "site.exam_url uses {base_url} but none was given (--site-url or site.base_url)"
            raise SiteConfigError(msg)
        address = self.exam_url.format(base_url=(base or "").rstrip("/"), exam=int(exam))
        if urlsplit(address).scheme not in {"http", "https"}:
            msg = f"site.exam_url must give an http or https address, got {address!r}"
            raise SiteConfigError(msg)
        return address


class _Reader:
    """Reads the keys of one table and refuses any key it was not asked about."""

    def __init__(self, path: str, data: object) -> None:
        if not isinstance(data, Mapping):
            msg = f"{path}: must be a table"
            raise SiteConfigError(msg)
        self._path = path
        self._data: Mapping[str, object] = data
        self._read: set[str] = set()

    def _key(self, key: str) -> str:
        return f"{self._path}.{key}" if self._path else key

    def _take(self, key: str, *, required: bool) -> object | None:
        self._read.add(key)
        if key not in self._data:
            if required:
                kind = "section" if key.isidentifier() and not self._path else "key"
                msg = f"{self._key(key)}: required {kind} is missing"
                raise SiteConfigError(msg)
            return None
        return self._data[key]

    def section(self, key: str) -> _Reader:
        return _Reader(self._key(key), self._take(key, required=True))

    def optional_section(self, key: str) -> _Reader | None:
        raw = self._take(key, required=False)
        return None if raw is None else _Reader(self._key(key), raw)

    def text(self, key: str, *, required: bool = True) -> str | None:
        raw = self._take(key, required=required)
        if raw is None:
            return None
        if not isinstance(raw, str) or not raw.strip():
            msg = f"{self._key(key)}: must be a non-empty string"
            raise SiteConfigError(msg)
        return raw.strip()

    def positive_int(self, key: str, default: int) -> int:
        raw = self._take(key, required=False)
        if raw is None:
            return default
        if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
            msg = f"{self._key(key)}: must be a positive integer"
            raise SiteConfigError(msg)
        return raw

    def texts(self, key: str) -> tuple[str, ...]:
        raw = self._take(key, required=False)
        if raw is None:
            return ()
        if not isinstance(raw, list) or not all(isinstance(i, str) and i.strip() for i in raw):
            msg = f"{self._key(key)}: must be a list of non-empty strings"
            raise SiteConfigError(msg)
        return tuple(raw)

    def table(self, key: str) -> Mapping[str, object]:
        raw = self._take(key, required=False)
        if raw is None:
            return {}
        if not isinstance(raw, Mapping):
            msg = f"{self._key(key)}: must be a table"
            raise SiteConfigError(msg)
        return raw

    def raw(self, key: str) -> object | None:
        return self._take(key, required=False)

    def done(self) -> None:
        unknown = sorted(set(self._data) - self._read)
        if unknown:
            known = ", ".join(sorted(self._read))
            msg = f"{self._key(unknown[0])}: unknown key; known keys here: {known}"
            raise SiteConfigError(msg)


def _kind_rule(reader: _Reader) -> KindRule:
    source = reader.text("source", required=False) or "attribute"
    if source not in KIND_SOURCES:
        msg = (
            f"questions.kind.source: must be one of {', '.join(repr(s) for s in KIND_SOURCES)}, "
            f"got {source!r}"
        )
        raise SiteConfigError(msg)
    selector = reader.text("selector", required=False)
    attribute = reader.text("attribute", required=source == "attribute")
    value_map: dict[str, QuestionKind] = {}
    for site_value, kind in reader.table("values").items():
        try:
            value_map[str(site_value)] = QuestionKind(str(kind))
        except ValueError:
            valid = ", ".join(k.value for k in QuestionKind)
            msg = f"questions.kind.values: {kind!r} is not a kind; choose one of {valid}"
            raise SiteConfigError(msg) from None
    boolean_options = reader.texts("boolean_options")
    reader.done()
    return KindRule(source, selector, attribute, value_map, boolean_options)


def _questions(reader: _Reader) -> QuestionSelectors:
    kind_reader = reader.optional_section("kind")
    kind = _kind_rule(kind_reader) if kind_reader else KindRule("input")
    questions = QuestionSelectors(
        text=reader.text("text") or "",
        option=reader.text("option") or "",
        kind=kind,
        option_text=reader.text("option_text", required=False),
        option_control=reader.text("option_control", required=False),
    )
    reader.done()
    return questions


def _navigation(reader: _Reader) -> NavigationSelectors:
    navigation = NavigationSelectors(
        next=reader.text("next") or "",
        finish=reader.text("finish", required=False),
        finish_confirm=reader.text("finish_confirm", required=False),
    )
    reader.done()
    return navigation


def _feedback(reader: _Reader) -> FeedbackSelectors:
    feedback = FeedbackSelectors(
        entry=reader.text("entry") or "",
        question=reader.text("question") or "",
        option=reader.text("option") or "",
        option_text=reader.text("option_text") or "",
        option_correct=reader.text("option_correct") or "",
        option_wrong=reader.text("option_wrong") or "",
        entry_correct=reader.text("entry_correct") or "",
    )
    reader.done()
    return feedback


def _viewport(reader: _Reader) -> tuple[int, int] | None:
    raw = reader.raw("viewport")
    if raw is None:
        return None
    if (
        not isinstance(raw, list)
        or len(raw) != 2
        or not all(isinstance(i, int) and not isinstance(i, bool) and i > 0 for i in raw)
    ):
        msg = "site.viewport: must be [width, height], two positive integers"
        raise SiteConfigError(msg)
    return (raw[0], raw[1])


def _exam_url(reader: _Reader) -> str:
    template = reader.text("exam_url") or ""
    fields = {name for _, name, _, _ in Formatter().parse(template) if name is not None}
    unknown = sorted(fields - _PLACEHOLDERS)
    if unknown:
        msg = f"site.exam_url: unknown placeholder {{{unknown[0]}}}; use {{base_url}} and {{exam}}"
        raise SiteConfigError(msg)
    if "exam" not in fields:
        msg = "site.exam_url: must contain the {exam} placeholder"
        raise SiteConfigError(msg)
    return template


def parse_site_config(data: Mapping[str, object]) -> SiteConfig:
    """Validate a parsed configuration. Raises ``SiteConfigError`` naming the faulty key."""
    root = _Reader("", data)
    site = root.section("site")
    if site.raw("permission_confirmed") is not True:
        msg = (
            "site.permission_confirmed: must be true. Set it only if you have permission to "
            "automate this site; you are responsible for that"
        )
        raise SiteConfigError(msg)
    questions = root.section("questions")
    navigation = root.section("navigation")
    results = root.section("results")
    feedback = root.section("feedback")
    start = root.optional_section("start")
    text = root.optional_section("text")
    root.done()

    name = site.text("name", required=False) or "configured-site"
    exam_url = _exam_url(site)
    base_url = site.text("base_url", required=False)
    timeout_ms = site.positive_int("timeout_ms", DEFAULT_TIMEOUT_MS)
    not_found = site.text("not_found", required=False)
    viewport = _viewport(site)
    site.done()

    ready = results.text("ready") or ""
    results.done()

    steps = start.texts("steps") if start else ()
    if start:
        start.done()
    prefixes = text.texts("strip_prefixes") if text else ()
    if text:
        text.done()

    return SiteConfig(
        name=name,
        exam_url=exam_url,
        questions=_questions(questions),
        navigation=_navigation(navigation),
        results_ready=ready,
        feedback=_feedback(feedback),
        base_url=base_url,
        timeout_ms=timeout_ms,
        not_found=not_found,
        viewport=viewport,
        start_steps=steps,
        text=TextRules(prefixes),
    )


def load_site_config(path: Path) -> SiteConfig:
    """Read and validate a TOML site configuration."""
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except OSError as error:
        msg = f"{path}: cannot be read ({error.strerror or error})"
        raise SiteConfigError(msg) from error
    except tomllib.TOMLDecodeError as error:
        msg = f"{path}: not valid TOML ({error})"
        raise SiteConfigError(msg) from error
    try:
        return parse_site_config(data)
    except SiteConfigError as error:
        msg = f"{path}: {error}"
        raise SiteConfigError(msg) from error
