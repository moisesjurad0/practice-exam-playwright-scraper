"""The one place that reads the wall clock."""

import datetime


def utc_now() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat()
