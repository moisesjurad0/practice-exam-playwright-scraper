"""Answer store in a JSON file: learning that survives between runs, with no API at all."""

import json
from pathlib import Path
from typing import TypedDict

from exam_bot.domain import ExamKnowledge, ExamNumber, Fact, QuestionKind


class _Entry(TypedDict):
    question: str
    kind: str
    option: str
    is_correct: bool


class JsonFileAnswerStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self, exam: ExamNumber) -> ExamKnowledge:
        knowledge = ExamKnowledge(exam)
        knowledge.learn(
            Fact(e["question"], QuestionKind(e["kind"]), e["option"], is_correct=e["is_correct"])
            for e in self._read().get(str(int(exam)), [])
        )
        return knowledge

    def save(self, exam: ExamNumber, facts: list[Fact]) -> None:
        data = self._read()
        known = {(e["question"], e["option"]): e for e in data.get(str(int(exam)), [])}
        for f in facts:
            known[(f.question, f.option)] = _Entry(
                question=f.question, kind=f.kind.value, option=f.option, is_correct=f.is_correct
            )
        data[str(int(exam))] = list(known.values())
        self._path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _read(self) -> dict[str, list[_Entry]]:
        if not self._path.exists():
            return {}
        loaded: dict[str, list[_Entry]] = json.loads(self._path.read_text(encoding="utf-8"))
        return loaded
