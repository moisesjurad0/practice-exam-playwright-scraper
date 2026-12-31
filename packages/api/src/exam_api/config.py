"""Settings read from environment variables."""

import os
from collections.abc import Mapping
from dataclasses import dataclass

STORES = ("memory", "dynamodb")


class ConfigError(Exception):
    """The environment does not describe a runnable configuration."""


@dataclass(frozen=True, slots=True)
class Settings:
    """``STORE`` memory|dynamodb, ``API_TABLE_PYSICAL_ID`` table name, ``CORS_ORIGINS``
    comma-separated allowed origins (none by default), ``ROOT_PATH`` URL prefix of a proxy.
    """

    store: str = "memory"
    table_name: str | None = None
    cors_origins: tuple[str, ...] = ()
    root_path: str = ""

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if env is None else env
        store = env.get("STORE", "memory")
        if store not in STORES:
            raise ConfigError(f"STORE must be one of {', '.join(STORES)}, got {store!r}")
        origins = tuple(o.strip() for o in env.get("CORS_ORIGINS", "").split(",") if o.strip())
        if "*" in origins:
            raise ConfigError("CORS_ORIGINS must list explicit origins, not '*'")
        return cls(
            store=store,
            table_name=env.get("API_TABLE_PYSICAL_ID") or None,
            cors_origins=origins,
            root_path=env.get("ROOT_PATH", ""),
        )
