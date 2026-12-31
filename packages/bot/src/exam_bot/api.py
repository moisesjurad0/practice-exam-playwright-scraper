"""The bot's HTTP API: ``GET /ok``, ``POST /run/{exam}`` and ``GET /run/{exam}`` (what happened)."""

import logging
import threading
from collections.abc import Callable
from typing import Annotated

from fastapi import FastAPI, Path

from exam_bot.application import LearningReport
from exam_bot.domain import ExamNumber

log = logging.getLogger("exam_bot")

type Background = Callable[[Callable[[], None]], None]


def _in_thread(task: Callable[[], None]) -> None:
    threading.Thread(target=task, daemon=True).start()


def create_app(
    run_exam: Callable[[ExamNumber], LearningReport],
    background: Background = _in_thread,
) -> FastAPI:
    """Build the API. The work is injected, so tests need no browser and no network."""
    app = FastAPI(title="exam-bot API", version="0.1.0")
    app.state.running = set()
    app.state.outcomes = {}  # exam -> the report of its last run, or "failed"

    @app.get("/")
    @app.get("/ok")
    def ok() -> dict[str, str]:
        return {"API_status": "OK"}

    @app.post("/run/{exam}")
    def run_bot(exam: Annotated[int, Path(ge=1)]) -> dict[str, str]:
        if exam in app.state.running:
            return {"message": "Task already executing/busy"}
        app.state.running.add(exam)
        app.state.outcomes.pop(exam, None)

        def task() -> None:
            try:
                app.state.outcomes[exam] = run_exam(ExamNumber(exam))
            except Exception:
                app.state.outcomes[exam] = "failed"
                log.exception("run of exam %s failed", exam)
            finally:
                app.state.running.discard(exam)

        background(task)
        return {"message": "task queued.."}

    @app.get("/run/{exam}")
    def run_status(exam: Annotated[int, Path(ge=1)]) -> dict[str, object]:
        """What the last run of this exam did. A failure shows no detail; the log has it."""
        outcome = app.state.outcomes.get(exam)
        status = "running" if exam in app.state.running else "idle"
        attempts: list[dict[str, int]] = []
        if exam not in app.state.running and outcome == "failed":
            status = "failed"
        elif exam not in app.state.running and isinstance(outcome, LearningReport):
            status = "finished"
            attempts = [
                {
                    "number": a.number,
                    "correct": a.score.correct,
                    "total": a.score.total,
                    "percent": a.score.percent,
                    "new_answers": a.new_facts,
                }
                for a in outcome.attempts
            ]
        mastered = isinstance(outcome, LearningReport) and outcome.mastered
        return {"exam": exam, "status": status, "attempts": attempts, "mastered": mastered}

    return app
