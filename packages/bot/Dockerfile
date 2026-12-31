# Bot image: the exam-bot API plus a Chromium it can drive.
# Build from the REPOSITORY ROOT:  docker build -f packages/bot/Dockerfile -t exam-bot .
# CI builds this image, starts it and runs the bundled sample exam inside it (.github/workflows/ci.yml).
FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Resolve from the lock first so this layer is cached until dependencies change.
COPY pyproject.toml uv.lock ./
COPY packages/api/pyproject.toml packages/api/README.md packages/api/
COPY packages/bot/pyproject.toml packages/bot/README.md packages/bot/
RUN mkdir -p packages/api/src/exam_api packages/bot/src/exam_bot \
    && touch packages/api/src/exam_api/__init__.py packages/bot/src/exam_bot/__init__.py \
    && uv sync --frozen --no-dev --package exam-bot --no-install-workspace

COPY packages/bot/src packages/bot/src
# The Playwright driver's Node needs libatomic.so.1, which the slim image does not ship.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && rm -rf /var/lib/apt/lists/*

RUN uv sync --frozen --no-dev --package exam-bot --no-editable \
    && playwright install --with-deps chromium \
    && useradd --create-home bot \
    && chmod -R a+rX /ms-playwright

USER bot
EXPOSE 8080
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/ok')"
CMD ["exam-bot", "serve", "--serve-sample", "--host", "0.0.0.0", "--port", "8080"]
