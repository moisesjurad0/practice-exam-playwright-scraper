"""Request and response bodies of the wire contract (field names kept as in v1)."""

from dataclasses import asdict

from pydantic import BaseModel, ConfigDict, Field

from exam_api.domain.answer import AnswerCriteria, AnswerRecord


class AnswerIn(BaseModel):
    id: str
    answer_text: str
    exam_number: int
    question_type: str  # free text on purpose: not restricted to an enum
    is_correct: bool
    last_modified: str

    def to_record(self) -> AnswerRecord:
        return AnswerRecord(**self.model_dump())


class SearchIn(BaseModel):
    """Every field optional; the ones given are combined with AND."""

    id: str | None = None
    answer_text: str | None = None
    exam_number: int | None = None
    question_type: str | None = None
    is_correct: bool | None = None
    last_modified: str | None = None

    def to_criteria(self) -> AnswerCriteria:
        return AnswerCriteria(**self.model_dump())


class QueryEqIn(BaseModel):
    """The full key is mandatory; the other fields narrow the result."""

    id: str
    answer_text: str
    exam_number: int | None = None
    question_type: str | None = None
    is_correct: bool | None = None
    last_modified: str | None = None

    def to_criteria(self) -> AnswerCriteria:
        return AnswerCriteria(**self.model_dump(exclude={"id", "answer_text"}))


class AnswerOut(BaseModel):
    id: str
    answer_text: str
    exam_number: int
    question_type: str
    is_correct: bool
    last_modified: str


class ItemsOut(BaseModel):
    """``{"Items": [...], "Count": n}``, the shape the first version took from DynamoDB."""

    model_config = ConfigDict(populate_by_name=True)

    items: list[AnswerOut] = Field(alias="Items")
    count: int = Field(alias="Count")

    @classmethod
    def of(cls, records: list[AnswerRecord]) -> ItemsOut:
        return cls(Items=[AnswerOut(**asdict(r)) for r in records], Count=len(records))


class HttpStatusOut(BaseModel):
    status_code: int = Field(alias="HTTPStatusCode")


class WriteAckOut(BaseModel):
    """Compatibility quirk: a single write answers with a DynamoDB-style metadata block."""

    metadata: HttpStatusOut = Field(alias="ResponseMetadata")

    @classmethod
    def ok(cls) -> WriteAckOut:
        return cls(ResponseMetadata=HttpStatusOut(HTTPStatusCode=200))


class MessageOut(BaseModel):
    message: str
