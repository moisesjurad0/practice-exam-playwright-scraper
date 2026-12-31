"""The /questions routes. They only translate HTTP to handler calls and back."""

from fastapi import APIRouter

from exam_api.adapters.http.schemas import (
    AnswerIn,
    ItemsOut,
    MessageOut,
    QueryEqIn,
    SearchIn,
    WriteAckOut,
)
from exam_api.application.read.handlers import QueryHandlers
from exam_api.application.read.queries import (
    GetAnswer,
    ListAnswers,
    SearchBeginsWith,
    SearchContains,
    SearchExact,
)
from exam_api.application.write.commands import DeleteAnswer, PutAnswer, PutAnswers
from exam_api.application.write.handlers import CommandHandlers


def questions_router(commands: CommandHandlers, queries: QueryHandlers) -> APIRouter:
    router = APIRouter()

    @router.put("/")
    def put_item(item: AnswerIn) -> WriteAckOut:
        commands.put_answer(PutAnswer(item.to_record()))
        return WriteAckOut.ok()

    @router.put("/batch")
    def put_items(items: list[AnswerIn]) -> MessageOut:
        commands.put_answers(PutAnswers(tuple(i.to_record() for i in items)))
        return MessageOut(message="Items updated successfully")

    @router.get("/")
    def list_items() -> ItemsOut:
        return ItemsOut.of(queries.list_answers(ListAnswers()))

    @router.get("/{id}/{answer_text}")
    def get_item(id: str, answer_text: str) -> ItemsOut:
        found = queries.get_answer(GetAnswer(id, answer_text))
        return ItemsOut.of([found] if found else [])

    @router.delete("/{id}/{answer_text}")
    def delete_item(id: str, answer_text: str) -> WriteAckOut:
        commands.delete_answer(DeleteAnswer(id, answer_text))
        return WriteAckOut.ok()

    @router.post("/search/begins_with")
    def search_begins_with(body: SearchIn) -> ItemsOut:
        found = queries.search_begins_with(SearchBeginsWith(body.to_criteria()))
        return ItemsOut.of(found)

    @router.post("/search/contains")
    def search_contains(body: SearchIn) -> ItemsOut:
        return ItemsOut.of(queries.search_contains(SearchContains(body.to_criteria())))

    @router.post("/search/query_eq")
    def search_query_eq(body: QueryEqIn) -> ItemsOut:
        found = queries.search_exact(SearchExact(body.id, body.answer_text, body.to_criteria()))
        return ItemsOut.of(found)

    return router
