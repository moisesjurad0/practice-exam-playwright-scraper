"""The invented sample site is one configuration of the configured-site connector.

``sample_site/site.toml`` says how the sample site is laid out; this module loads it and builds
the connector for it. Nothing here is specific to a real site.
"""

from functools import cache
from pathlib import Path

from exam_bot.adapters.configured_site import ConfiguredSiteAdapter, StepObserver
from exam_bot.adapters.site_config import SiteConfig, load_site_config
from exam_bot.browser import BrowserOptions
from exam_bot.sample_server import SITE_DIR

SAMPLE_SITE_CONFIG_PATH = Path(str(SITE_DIR)) / "site.toml"


@cache
def sample_site_config() -> SiteConfig:
    return load_site_config(SAMPLE_SITE_CONFIG_PATH)


def sample_site_adapter(
    base_url: str,
    options: BrowserOptions | None = None,
    on_step: StepObserver | None = None,
) -> ConfiguredSiteAdapter:
    """The connector for the sample site served at ``base_url``."""
    return ConfiguredSiteAdapter(sample_site_config(), base_url, options, on_step)
