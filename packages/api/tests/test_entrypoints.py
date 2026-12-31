"""Configuration and the two entrypoints (local run and AWS Lambda)."""

import importlib
import json
import sys
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

from exam_api.adapters.memory import InMemoryAnswerStore
from exam_api.config import ConfigError, Settings
from exam_api.domain.answer import AnswerRecord

TABLE_NAME = "Answers"

Make = Callable[..., AnswerRecord]
MakeTable = Callable[[], Any]
BASE = "/api/v1/questions"


# --- settings ----------------------------------------------------------------


def test_settings_defaults_are_local_and_closed() -> None:
    settings = Settings.from_env({})
    assert settings.store == "memory"
    assert settings.table_name is None
    assert settings.cors_origins == ()
    assert settings.root_path == ""


def test_settings_read_the_environment() -> None:
    settings = Settings.from_env(
        {
            "STORE": "dynamodb",
            "API_TABLE_PYSICAL_ID": "Answers",
            "CORS_ORIGINS": "https://a.example, https://b.example,",
            "ROOT_PATH": "/Prod",
        }
    )
    assert settings.store == "dynamodb"
    assert settings.table_name == "Answers"
    assert settings.cors_origins == ("https://a.example", "https://b.example")
    assert settings.root_path == "/Prod"


def test_a_wildcard_origin_is_refused() -> None:
    with pytest.raises(ConfigError, match="CORS_ORIGINS"):
        Settings.from_env({"CORS_ORIGINS": "*"})


def test_an_unknown_store_is_refused() -> None:
    with pytest.raises(ConfigError, match="STORE"):
        Settings.from_env({"STORE": "redis"})


# --- local entrypoint -----------------------------------------------------------


def test_local_app_serves_from_memory_without_any_aws_setup(
    monkeypatch: pytest.MonkeyPatch, make_item: Callable[..., dict[str, Any]]
) -> None:
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_DEFAULT_REGION"):
        monkeypatch.delenv(name, raising=False)
    from exam_api.entrypoints.local import app

    client = TestClient(app)
    client.put(f"{BASE}/", json=make_item())
    assert client.get(f"{BASE}/q1/Paris").json()["Count"] == 1


def test_create_app_uses_the_store_it_is_given(make_answer: Make) -> None:
    from exam_api.entrypoints.local import create_app

    store = InMemoryAnswerStore()
    store.put(make_answer())
    client = TestClient(create_app(store))
    assert client.get(f"{BASE}/").json()["Count"] == 1


def test_create_app_builds_a_fresh_empty_store_each_time() -> None:
    from exam_api.entrypoints.local import create_app

    first, second = TestClient(create_app()), TestClient(create_app())
    first.put(
        f"{BASE}/",
        json={
            "id": "q",
            "answer_text": "a",
            "exam_number": 1,
            "question_type": "RADIO",
            "is_correct": True,
            "last_modified": "x",
        },
    )
    assert second.get(f"{BASE}/").json()["Count"] == 0


def test_local_app_reads_cors_origins_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from exam_api.entrypoints.local import create_app

    monkeypatch.setenv("CORS_ORIGINS", "https://site.example")
    client = TestClient(create_app())
    response = client.get("/ok", headers={"Origin": "https://site.example"})
    assert response.headers["access-control-allow-origin"] == "https://site.example"


# --- lambda entrypoint ------------------------------------------------------------


def api_gateway_event(method: str, path: str, body: Any = None) -> dict[str, Any]:
    return {
        "resource": "/{proxy+}",
        "path": path,
        "httpMethod": method,
        "headers": {"Content-Type": "application/json", "Host": "example.test"},
        "multiValueHeaders": {"Content-Type": ["application/json"], "Host": ["example.test"]},
        "queryStringParameters": None,
        "multiValueQueryStringParameters": None,
        "pathParameters": {"proxy": path.lstrip("/")},
        "stageVariables": None,
        "requestContext": {
            "resourcePath": "/{proxy+}",
            "httpMethod": method,
            "path": f"/Prod{path}",
            "stage": "Prod",
            "requestId": "test",
            "identity": {"sourceIp": "127.0.0.1"},
        },
        "body": json.dumps(body) if body is not None else None,
        "isBase64Encoded": False,
    }


def reload_lambda_module() -> Any:
    sys.modules.pop("exam_api.entrypoints.lambda_handler", None)
    return importlib.import_module("exam_api.entrypoints.lambda_handler")


def test_importing_the_lambda_module_touches_no_aws_resource(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import boto3

    def forbidden(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("boto3.resource must not run at import time")

    monkeypatch.setattr(boto3, "resource", forbidden)
    monkeypatch.delenv("API_TABLE_PYSICAL_ID", raising=False)
    module = reload_lambda_module()
    assert callable(module.handler)


def test_lambda_handler_serves_the_api_from_dynamodb(
    monkeypatch: pytest.MonkeyPatch,
    make_item: Callable[..., dict[str, Any]],
    create_table: MakeTable,
) -> None:
    monkeypatch.setenv("API_TABLE_PYSICAL_ID", TABLE_NAME)
    with mock_aws():
        create_table()
        module = reload_lambda_module()
        put = module.handler(api_gateway_event("PUT", "/api/v1/questions/", make_item()), None)
        assert put["statusCode"] == 200
        got = module.handler(api_gateway_event("GET", "/api/v1/questions/q1/Paris"), None)
        assert got["statusCode"] == 200
        assert json.loads(got["body"])["Count"] == 1


def test_lambda_handler_without_a_table_name_fails_clearly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("API_TABLE_PYSICAL_ID", raising=False)
    module = reload_lambda_module()
    with pytest.raises(ConfigError, match="API_TABLE_PYSICAL_ID"):
        module.handler(api_gateway_event("GET", "/ok"), None)


def test_dynamodb_store_without_a_table_name_is_refused() -> None:
    from exam_api.composition import build_store

    with pytest.raises(ConfigError, match="API_TABLE_PYSICAL_ID"):
        build_store(Settings(store="dynamodb"))


def test_dynamodb_store_is_built_from_the_table_name(
    create_table: MakeTable, make_answer: Make
) -> None:
    from exam_api.composition import build_store

    with mock_aws():
        create_table()
        store = build_store(Settings(store="dynamodb", table_name=TABLE_NAME))
        store.put(make_answer())
        assert store.get("q1", "Paris") == make_answer()
