from pathlib import Path

from exam_bot.adapters.file_store import JsonFileAnswerStore
from exam_bot.domain import ExamNumber, Fact, QuestionKind

EXAM = ExamNumber(1)


def test_a_missing_file_is_an_empty_knowledge(tmp_path: Path) -> None:
    assert JsonFileAnswerStore(tmp_path / "answers.json").load(EXAM).question_count == 0


def test_what_one_run_saves_the_next_run_loads(tmp_path: Path) -> None:
    path = tmp_path / "answers.json"
    JsonFileAnswerStore(path).save(EXAM, [Fact("Q", QuestionKind.RADIO, "a", is_correct=True)])

    knowledge = JsonFileAnswerStore(path).load(EXAM)

    assert knowledge.about("Q").correct == {"a"}


def test_exams_do_not_mix_in_one_file(tmp_path: Path) -> None:
    store = JsonFileAnswerStore(tmp_path / "answers.json")
    store.save(ExamNumber(1), [Fact("Q", QuestionKind.RADIO, "a", is_correct=True)])
    store.save(ExamNumber(2), [Fact("Q", QuestionKind.RADIO, "b", is_correct=False)])

    assert store.load(ExamNumber(1)).about("Q").correct == {"a"}
    assert store.load(ExamNumber(2)).about("Q").correct == frozenset()
