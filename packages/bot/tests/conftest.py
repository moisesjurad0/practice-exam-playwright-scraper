from collections.abc import Iterator

import pytest

from exam_bot.sample_server import serve_sample_site


@pytest.fixture(scope="session")
def sample_site_url() -> Iterator[str]:
    with serve_sample_site() as url:
        yield url
