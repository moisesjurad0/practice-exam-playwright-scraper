"""Builds the FastAPI application from already-wired handlers."""

from collections.abc import Sequence

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from exam_api.adapters.http.routes import questions_router
from exam_api.application.read.handlers import QueryHandlers
from exam_api.application.write.handlers import CommandHandlers

DESCRIPTION = """Stores and searches the answers collected for practice questions.

Not for production: there is no authentication on any route."""


def build_app(
    commands: CommandHandlers,
    queries: QueryHandlers,
    *,
    cors_origins: Sequence[str] = (),
    root_path: str = "",
) -> FastAPI:
    """CORS is closed unless ``cors_origins`` lists the allowed origins."""
    app = FastAPI(
        title="Questions API", description=DESCRIPTION, version="0.1.0", root_path=root_path
    )
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(cors_origins),
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.get("/ok")
    @app.get("/test")
    def ok() -> str:
        return "ok"

    app.include_router(
        questions_router(commands, queries), prefix="/api/v1/questions", tags=["Questions"]
    )
    return app
