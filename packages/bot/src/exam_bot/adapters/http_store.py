"""Answer store backed by the Questions API.

This adapter is the anti-corruption layer between the bot's language (facts about options)
and the API's published language (one flat record per answer). Only here do the two meet.
"""

from collections.abc import Callable

import httpx

from exam_bot.clock import utc_now
from exam_bot.domain import ExamKnowledge, ExamNumber, Fact, QuestionKind


class StoreError(RuntimeError):
    """The store refused or failed to answer."""


class HttpAnswerStore:
    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        client: httpx.Client | None = None,
        clock: Callable[[], str] = utc_now,
        timeout: float = 30.0,
    ) -> None:
        self._base = f"{base_url.rstrip('/')}/api/v1/questions"
        self._headers = {"x-api-key": api_key} if api_key else {}
        self._client = client or httpx.Client(timeout=timeout)
        self._clock = clock

    def load(self, exam: ExamNumber) -> ExamKnowledge:
        response = self._send("POST", "/search/contains", {"exam_number": int(exam)})
        knowledge = ExamKnowledge(exam)
        knowledge.learn(
            Fact(
                question=item["id"],
                kind=QuestionKind(item["question_type"]),
                option=item["answer_text"],
                is_correct=bool(item["is_correct"]),
            )
            for item in response.json()["Items"]
        )
        return knowledge

    def save(self, exam: ExamNumber, facts: list[Fact]) -> None:
        if not facts:
            return
        stamp = self._clock()
        records = [
            {
                "id": f.question,
                "exam_number": int(exam),
                "question_type": f.kind.value,
                "answer_text": f.option,
                "is_correct": f.is_correct,
                "last_modified": stamp,
            }
            for f in facts
        ]
        self._send("PUT", "/batch", records)

    def _send(self, method: str, path: str, body: object) -> httpx.Response:
        try:
            response = self._client.request(
                method, f"{self._base}{path}", json=body, headers=self._headers
            )
        except httpx.HTTPError as error:
            msg = f"could not reach the Questions API: {error}"
            raise StoreError(msg) from error
        if response.status_code >= httpx.codes.BAD_REQUEST:
            msg = f"Questions API answered {response.status_code}: {response.text}"
            raise StoreError(msg)
        return response
