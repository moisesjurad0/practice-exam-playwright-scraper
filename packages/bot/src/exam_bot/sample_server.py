"""Serve the invented sample site over HTTP, for the demo, the tests and the recorder."""

import functools
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources

SITE_DIR = resources.files("exam_bot") / "sample_site"


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        """Keep test and demo output free of request logs."""


@contextmanager
def serve_sample_site(host: str = "127.0.0.1", port: int = 0) -> Iterator[str]:
    """Serve the sample site and yield its base URL. ``port=0`` picks a free port."""
    with resources.as_file(SITE_DIR) as directory:
        handler = functools.partial(_QuietHandler, directory=str(directory))
        server = ThreadingHTTPServer((host, port), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://{host}:{server.server_address[1]}"
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
