"""Local run: ``uv run uvicorn exam_api.entrypoints.local:app`` (in-memory, not persistent)."""

from fastapi import FastAPI

from exam_api.composition import AnswerStore, build_application, build_store
from exam_api.config import Settings


def create_app(store: AnswerStore | None = None) -> FastAPI:
    """An app over ``store``, or over the store ``STORE`` asks for (memory by default)."""
    settings = Settings.from_env()
    return build_application(store if store is not None else build_store(settings), settings)


app = create_app()
