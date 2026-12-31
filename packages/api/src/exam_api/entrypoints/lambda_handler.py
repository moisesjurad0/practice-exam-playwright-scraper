"""AWS Lambda entrypoint (API Gateway proxy). Backed by DynamoDB, table name from the env."""

from functools import lru_cache
from typing import Any

from mangum import Mangum
from mangum.types import LambdaContext

from exam_api.composition import build_application
from exam_api.config import ConfigError, Settings


@lru_cache(maxsize=1)
def _asgi() -> Mangum:
    """Built on the first invocation, so importing this module needs no AWS access."""
    from exam_api.adapters.dynamodb import DynamoDbAnswerStore

    settings = Settings.from_env()
    if not settings.table_name:
        raise ConfigError("API_TABLE_PYSICAL_ID is required")
    store = DynamoDbAnswerStore.from_table_name(settings.table_name)
    return Mangum(build_application(store, settings), lifespan="off")


def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    return _asgi()(event, context)
