"""The dependency rule, enforced: import-linter runs the contracts of ``.importlinter``.

``test_the_repository_obeys_its_contracts`` checks the real packages. The other tests prove the
rule bites: each builds a tiny clean package, shows the contracts pass on it, then adds one
forbidden import and shows the run fails naming the broken contract.
"""

import configparser
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / ".importlinter"
FAKE = "fakeapi"

_RUNNER = (
    "import sys\n"
    "from importlinter.cli import lint_imports\n"
    "sys.exit(lint_imports(config_filename=sys.argv[1], no_cache=True, no_logo=True))\n"
)


def run_contracts(config: Path, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run import-linter on ``config`` from ``cwd``; the same call on Windows and Linux."""
    return subprocess.run(
        [sys.executable, "-c", _RUNNER, str(config)],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_repository_obeys_its_contracts() -> None:
    result = run_contracts(CONFIG, ROOT)
    assert result.returncode == 0, f"dependency rule broken:\n{result.stdout}\n{result.stderr}"


def _write(path: Path, text: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fake_config(tmp_path: Path) -> Path:
    """The API contracts of the real file, re-pointed at the scratch package."""
    real = configparser.ConfigParser()
    real.read(CONFIG, encoding="utf-8")
    fake = configparser.ConfigParser()
    fake["importlinter"] = {"root_packages": f"\n{FAKE}", "include_external_packages": "True"}
    for name in real.sections():
        if name.startswith("importlinter:contract:api-"):
            fake[name] = {k: v.replace("exam_api", FAKE) for k, v in real[name].items()}
    path = tmp_path / ".importlinter"
    with path.open("w", encoding="utf-8") as handle:
        fake.write(handle)
    return path


@pytest.fixture
def fake_api(tmp_path: Path) -> Path:
    """A clean package with the same shape as ``exam_api``; returns its config file."""
    pkg = tmp_path / FAKE
    for module in (
        "__init__",
        "domain/__init__",
        "application/__init__",
        "application/write/__init__",
        "application/read/__init__",
        "adapters/__init__",
        "entrypoints/__init__",
    ):
        _write(pkg / f"{module}.py")
    _write(pkg / "composition.py", f"from {FAKE} import adapters\n")
    _write(pkg / "application/write/handlers.py", f"from {FAKE}.domain import answer\n")
    _write(pkg / "domain/answer.py")
    return _fake_config(tmp_path)


@pytest.mark.parametrize(
    ("module", "source", "broken"),
    [
        pytest.param(
            "domain/leak.py",
            f"from {FAKE}.adapters import store\n",
            "api-layers",
            id="domain-imports-an-adapter",
        ),
        pytest.param(
            "application/write/handlers.py",
            f"from {FAKE}.application.read import queries\n",
            "api-write-and-read-are-independent",
            id="write-side-imports-read-side",
        ),
        pytest.param(
            "domain/answer.py",
            "import boto3\n",
            "api-core-has-no-frameworks",
            id="domain-imports-boto3",
        ),
        pytest.param(
            "application/read/handlers.py",
            "from fastapi import FastAPI\n",
            "api-core-has-no-frameworks",
            id="application-imports-fastapi",
        ),
    ],
)
def test_a_forbidden_import_breaks_the_build(
    fake_api: Path, module: str, source: str, broken: str
) -> None:
    root = fake_api.parent
    _write(root / FAKE / "adapters/store.py")
    _write(root / FAKE / "application/read/queries.py")
    assert run_contracts(fake_api, root).returncode == 0, "the clean package must pass first"

    _write(root / FAKE / module, source)
    result = run_contracts(fake_api, root)

    assert result.returncode != 0
    assert broken in result.stdout
    assert "BROKEN" in result.stdout


# ---------------------------------------------------------------- the bot's contracts bite too

FAKE_BOT = "fakebot"


def _fake_bot_config(tmp_path: Path) -> Path:
    real = configparser.ConfigParser()
    real.read(CONFIG, encoding="utf-8")
    fake = configparser.ConfigParser()
    fake["importlinter"] = {"root_packages": f"\n{FAKE_BOT}", "include_external_packages": "True"}
    for name in real.sections():
        if name.startswith("importlinter:contract:bot-") and "separate-contexts" not in name:
            fake[name] = {k: v.replace("exam_bot", FAKE_BOT) for k, v in real[name].items()}
    path = tmp_path / ".importlinter"
    with path.open("w", encoding="utf-8") as handle:
        fake.write(handle)
    return path


@pytest.mark.parametrize(
    ("module", "source", "broken"),
    [
        pytest.param(
            "application/leak.py",
            f"from {FAKE_BOT}.adapters import file_store\n",
            "bot-layers",
            id="application-imports-an-adapter",
        ),
        pytest.param(
            "domain/leak.py",
            "import httpx\n",
            "bot-core-has-no-frameworks",
            id="domain-imports-httpx",
        ),
        pytest.param(
            "application/leak.py",
            "from playwright.sync_api import Page\n",
            "bot-core-has-no-frameworks",
            id="application-imports-playwright",
        ),
        pytest.param(
            "adapters/memory_store.py",
            f"from {FAKE_BOT}.adapters import file_store\n",
            "bot-adapters-are-independent",
            id="one-adapter-imports-another",
        ),
    ],
)
def test_a_forbidden_import_in_the_bot_breaks_the_build(
    tmp_path: Path, module: str, source: str, broken: str
) -> None:
    pkg = tmp_path / FAKE_BOT
    for init in (
        "__init__",
        "domain/__init__",
        "application/__init__",
        "adapters/__init__",
        "cli",
        "plugins",
        "api",
        "testing",
    ):
        _write(pkg / f"{init}.py")
    for adapter in (
        "file_store",
        "http_store",
        "memory_store",
        "configured_site",
        "simulated_site",
    ):
        _write(pkg / f"adapters/{adapter}.py")
    config = _fake_bot_config(tmp_path)
    assert run_contracts(config, tmp_path).returncode == 0, "the clean package must pass first"

    _write(pkg / module, source)
    result = run_contracts(config, tmp_path)

    assert result.returncode != 0
    assert broken in result.stdout
