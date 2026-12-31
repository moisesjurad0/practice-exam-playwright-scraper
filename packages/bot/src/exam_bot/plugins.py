"""Plug points: the site, the answer store and the answering strategy are chosen by name.

Each registry maps a name to a small factory. To add an adapter: write it, make it pass the
matching contract suite in ``exam_bot.testing.contracts``, and add one line here. Entry points
or dynamic loading are deliberately not used (see docs/adr/0014).
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from exam_bot.adapters.configured_site import ConfiguredSiteAdapter
from exam_bot.adapters.file_store import JsonFileAnswerStore
from exam_bot.adapters.http_store import HttpAnswerStore
from exam_bot.adapters.memory_store import InMemoryAnswerStore
from exam_bot.adapters.simulated_site import SimulatedSite, sample_exams
from exam_bot.adapters.site_config import SiteConfigError, load_site_config
from exam_bot.application import LearnExam
from exam_bot.application.ports import AnswerStore, ExamSite
from exam_bot.browser import BrowserOptions
from exam_bot.domain import (
    AnsweringPolicy,
    FirstOptionGuesser,
    Guesser,
    GuessOnly,
    KnowledgeFirst,
    SeededRandomGuesser,
)
from exam_bot.sample import sample_site_adapter


class ConfigError(ValueError):
    """The configuration names something that does not exist or lacks a required value."""


@dataclass(frozen=True, slots=True)
class Settings:
    site: str = "sample"
    store: str = "memory"
    strategy: str = "learning"
    guesser: str = "first"
    seed: int = 0
    max_attempts: int = 5
    site_url: str | None = None
    site_config: Path | None = None
    api_url: str | None = None
    api_key: str | None = None
    store_path: Path | None = None
    browser: BrowserOptions = field(default_factory=BrowserOptions)


def _sample_site(settings: Settings) -> ExamSite:
    if not settings.site_url:
        msg = "the sample site needs site_url (the CLI can serve it with --serve-sample)"
        raise ConfigError(msg)
    return sample_site_adapter(settings.site_url, settings.browser)


def _configured_site(settings: Settings) -> ExamSite:
    if settings.site_config is None:
        msg = (
            "the configured site needs site_config (a TOML file, --site-config on the command line)"
        )
        raise ConfigError(msg)
    try:
        config = load_site_config(settings.site_config)
    except SiteConfigError as error:
        raise ConfigError(str(error)) from error
    return ConfiguredSiteAdapter(config, settings.site_url, settings.browser)


def _file_store(settings: Settings) -> AnswerStore:
    if settings.store_path is None:
        msg = "the file store needs store_path"
        raise ConfigError(msg)
    return JsonFileAnswerStore(settings.store_path)


def _http_store(settings: Settings) -> AnswerStore:
    if not settings.api_url:
        msg = "the http store needs api_url"
        raise ConfigError(msg)
    return HttpAnswerStore(settings.api_url, api_key=settings.api_key)


SITES: Mapping[str, Callable[[Settings], ExamSite]] = {
    "sample": _sample_site,
    "configured": _configured_site,
    "simulated": lambda _settings: SimulatedSite(sample_exams()),
}
STORES: Mapping[str, Callable[[Settings], AnswerStore]] = {
    "memory": lambda _settings: InMemoryAnswerStore(),
    "file": _file_store,
    "http": _http_store,
}
GUESSERS: Mapping[str, Callable[[Settings], Guesser]] = {
    "first": lambda _settings: FirstOptionGuesser(),
    "random": lambda settings: SeededRandomGuesser(settings.seed),
}
STRATEGIES: Mapping[str, Callable[[Guesser], AnsweringPolicy]] = {
    "learning": KnowledgeFirst,
    "guess-only": GuessOnly,
}


def _pick[T](registry: Mapping[str, T], name: str, what: str) -> T:
    if name not in registry:
        msg = f"unknown {what} {name!r}; choose one of: {', '.join(registry)}"
        raise ConfigError(msg)
    return registry[name]


def build_site(settings: Settings) -> ExamSite:
    return _pick(SITES, settings.site, "site")(settings)


def build_store(settings: Settings) -> AnswerStore:
    return _pick(STORES, settings.store, "store")(settings)


def build_policy(settings: Settings) -> AnsweringPolicy:
    guesser = _pick(GUESSERS, settings.guesser, "guesser")(settings)
    return _pick(STRATEGIES, settings.strategy, "strategy")(guesser)


def learn_exam_from(settings: Settings) -> LearnExam:
    """The composition root of the bot: settings in, a ready use case out."""
    return LearnExam(
        build_site(settings),
        build_store(settings),
        build_policy(settings),
        max_attempts=settings.max_attempts,
    )
