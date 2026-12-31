"""Composition root: the one place where adapters are wired to handlers."""

from typing import Protocol

from fastapi import FastAPI

from exam_api.adapters.http.app import build_app
from exam_api.application.read.handlers import QueryHandlers
from exam_api.application.read.ports import AnswerReader
from exam_api.application.write.handlers import CommandHandlers
from exam_api.application.write.ports import AnswerWriter
from exam_api.config import ConfigError, Settings


class AnswerStore(AnswerWriter, AnswerReader, Protocol):
    """A store that offers both ports. Adapters implement it; handlers never ask for it."""


def build_store(settings: Settings) -> AnswerStore:
    """Create the store the settings ask for. AWS is only touched for ``dynamodb``."""
    if settings.store == "dynamodb":
        from exam_api.adapters.dynamodb import DynamoDbAnswerStore

        if not settings.table_name:
            raise ConfigError("API_TABLE_PYSICAL_ID is required for the dynamodb store")
        return DynamoDbAnswerStore.from_table_name(settings.table_name)

    from exam_api.adapters.memory import InMemoryAnswerStore

    return InMemoryAnswerStore()


def build_application(store: AnswerStore, settings: Settings) -> FastAPI:
    """Both ports are served by the same store; handlers only see the side they need."""
    return build_app(
        CommandHandlers(store),
        QueryHandlers(store),
        cors_origins=settings.cors_origins,
        root_path=settings.root_path,
    )
