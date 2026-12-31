import socket
import threading
import time
from collections.abc import Iterator

import pytest
import uvicorn

from exam_api.adapters.memory import InMemoryAnswerStore
from exam_api.entrypoints.local import create_app
from exam_bot.sample_server import serve_sample_site


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


@pytest.fixture(scope="session")
def sample_site_url() -> Iterator[str]:
    with serve_sample_site() as url:
        yield url


@pytest.fixture
def api_url() -> Iterator[str]:
    """A Questions API with a fresh in-memory store, listening on a free local port."""
    port = _free_port()
    config = uvicorn.Config(
        create_app(InMemoryAnswerStore()), host="127.0.0.1", port=port, log_level="warning"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            msg = "the API did not start"
            raise RuntimeError(msg)
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)
