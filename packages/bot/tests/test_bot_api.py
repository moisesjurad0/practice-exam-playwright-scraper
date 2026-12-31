from fastapi.testclient import TestClient

from exam_bot.api import create_app
from exam_bot.application import AttemptResult, LearningReport
from exam_bot.domain import ExamNumber, Score


def make_client(calls: list[ExamNumber]) -> tuple[TestClient, object]:
    def run_exam(exam: ExamNumber) -> LearningReport:
        calls.append(exam)
        return LearningReport(attempts=(AttemptResult(1, Score(1, 1), 0),))

    app = create_app(run_exam, background=lambda task: task())
    return TestClient(app), app


def test_ok_endpoint() -> None:
    client, _ = make_client([])

    assert client.get("/ok").json() == {"API_status": "OK"}


def test_run_starts_the_exam_and_says_it_is_queued() -> None:
    calls: list[ExamNumber] = []
    client, _ = make_client(calls)

    response = client.post("/run/1")

    assert response.status_code == 200
    assert response.json() == {"message": "task queued.."}
    assert calls == [ExamNumber(1)]


def test_run_refuses_an_exam_that_is_already_running() -> None:
    calls: list[ExamNumber] = []
    client, app = make_client(calls)
    app.state.running.add(1)  # type: ignore[attr-defined]

    response = client.post("/run/1")

    assert response.json() == {"message": "Task already executing/busy"}
    assert calls == []


def test_run_accepts_another_exam_while_one_is_running() -> None:
    # The first version of this bot raised KeyError (HTTP 500) here: it indexed a dict
    # of sessions with an exam number that was not in it.
    calls: list[ExamNumber] = []
    client, app = make_client(calls)
    app.state.running.add(1)  # type: ignore[attr-defined]

    response = client.post("/run/2")

    assert response.status_code == 200
    assert response.json() == {"message": "task queued.."}
    assert calls == [ExamNumber(2)]


def test_an_exam_can_run_again_after_a_failed_run() -> None:
    def failing(exam: ExamNumber) -> LearningReport:
        raise RuntimeError("page changed")

    app = create_app(failing, background=lambda task: task())
    client = TestClient(app)

    assert client.post("/run/1").status_code == 200
    assert app.state.running == set()


def test_exam_numbers_must_be_positive() -> None:
    client, _ = make_client([])

    assert client.post("/run/0").status_code == 422
    assert client.post("/run/abc").status_code == 422


def test_the_status_of_an_exam_that_never_ran_is_idle() -> None:
    client, _ = make_client([])

    assert client.get("/run/1").json() == {
        "exam": 1,
        "status": "idle",
        "attempts": [],
        "mastered": False,
    }


def test_the_status_of_a_running_exam_says_so() -> None:
    client, app = make_client([])
    app.state.running.add(1)  # type: ignore[attr-defined]

    assert client.get("/run/1").json()["status"] == "running"


def test_the_status_after_a_run_gives_every_attempt_and_whether_it_was_mastered() -> None:
    def run_exam(exam: ExamNumber) -> LearningReport:
        return LearningReport(
            attempts=(AttemptResult(1, Score(2, 5), 8), AttemptResult(2, Score(5, 5), 6))
        )

    client = TestClient(create_app(run_exam, background=lambda task: task()))
    client.post("/run/1")

    assert client.get("/run/1").json() == {
        "exam": 1,
        "status": "finished",
        "attempts": [
            {"number": 1, "correct": 2, "total": 5, "percent": 40, "new_answers": 8},
            {"number": 2, "correct": 5, "total": 5, "percent": 100, "new_answers": 6},
        ],
        "mastered": True,
    }


def test_the_status_after_a_failed_run_says_failed_and_hides_the_error() -> None:
    def failing(exam: ExamNumber) -> LearningReport:
        raise RuntimeError("secret detail from the page")

    client = TestClient(create_app(failing, background=lambda task: task()))
    client.post("/run/1")

    answer = client.get("/run/1")
    assert answer.json()["status"] == "failed"
    assert "secret" not in answer.text


def test_a_new_run_clears_the_previous_status() -> None:
    state = {"fail": True}

    def run_exam(exam: ExamNumber) -> LearningReport:
        if state["fail"]:
            raise RuntimeError("page changed")
        return LearningReport(attempts=(AttemptResult(1, Score(1, 1), 0),))

    client = TestClient(create_app(run_exam, background=lambda task: task()))
    client.post("/run/1")
    state["fail"] = False
    client.post("/run/1")

    assert client.get("/run/1").json()["status"] == "finished"


def test_the_status_needs_a_positive_exam_number() -> None:
    client, _ = make_client([])

    assert client.get("/run/0").status_code == 422
