"""The HTTP answer store must pass the same contract as the other stores, against the real API."""

from fastapi.testclient import TestClient

from exam_api.adapters.memory import InMemoryAnswerStore
from exam_api.entrypoints.local import create_app
from exam_bot.adapters.http_store import HttpAnswerStore
from exam_bot.application.ports import AnswerStore
from exam_bot.testing.contracts import AnswerStoreContract


class TestHttpAnswerStore(AnswerStoreContract):
    def make_store(self) -> AnswerStore:
        client = TestClient(create_app(InMemoryAnswerStore()))
        return HttpAnswerStore("http://testserver", client=client)
