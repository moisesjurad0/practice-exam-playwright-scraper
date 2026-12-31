"""The pieces of the EC2 host were written separately; these checks keep them agreeing.

Nothing here touches a cloud or runs Docker or Terraform. It reads the Dockerfile, the compose
template, the cloud-init config and the examples, and checks the facts that must match for a
container started by ``docker compose up -d`` on the host to be reachable and configured:
the port the bot listens on, the port the host publishes, the file that carries its settings
and the names of the settings it reads.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = ROOT / "packages" / "bot" / "Dockerfile"
HOST = ROOT / "infra" / "terraform" / "ec2-docker-host"
COMPOSE = HOST / "cloudinit_config" / "docker-compose.yml.tftpl"
ENV_EXAMPLE = HOST / "cloudinit_config" / ".env.example"
MAIN_TF = HOST / "main.tf"
TFVARS_EXAMPLE = HOST / "terraform.tfvars.example"

SETTINGS_THE_BOT_READS = {"EXAM_BOT_STORE", "EXAM_BOT_API_URL"}
"""Plain settings that may be written to the host's .env. Secrets never go there."""


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def container_port() -> int:
    """The port the bot listens on inside the container, from the Dockerfile CMD."""
    cmd = re.search(r"^CMD \[(.*)\]$", read(DOCKERFILE), re.MULTILINE)
    assert cmd, "the Dockerfile has no CMD in exec form"
    port = re.search(r'"--port",\s*"(\d+)"', cmd.group(1))
    assert port, "the Dockerfile CMD sets no --port"
    return int(port.group(1))


def test_the_dockerfile_exposes_and_listens_on_the_same_port() -> None:
    exposed = re.search(r"^EXPOSE (\d+)$", read(DOCKERFILE), re.MULTILINE)

    assert exposed
    assert int(exposed.group(1)) == container_port()


def test_the_bot_listens_on_every_interface_so_the_published_port_reaches_it() -> None:
    assert '"--host", "0.0.0.0"' in read(DOCKERFILE)


def test_the_host_publishes_port_80_to_the_port_the_bot_listens_on() -> None:
    mapping = re.search(r'^\s+- "(\d+):(\d+)"$', read(COMPOSE), re.MULTILINE)

    assert mapping, "the compose template publishes no port"
    assert mapping.group(1) == "80"  # the only ingress rule main.tf can open
    assert int(mapping.group(2)) == container_port()


def test_the_security_group_can_only_open_the_published_port() -> None:
    assert re.search(r"from_port\s*=\s*80\b", read(MAIN_TF))


def test_compose_reads_the_file_that_cloud_init_writes() -> None:
    written = re.search(r'path\s*=\s*"(/home/ec2-user/\.env)"', read(MAIN_TF))
    read_by_compose = re.search(r"^\s+env_file: (\S+)$", read(COMPOSE), re.MULTILINE)

    assert written
    assert read_by_compose
    assert read_by_compose.group(1) == written.group(1)


def env_names(text: str) -> set[str]:
    return set(re.findall(r"^\s*#?\s*([A-Z][A-Z0-9_]+)\s*=", text, re.MULTILINE))


def test_the_env_example_names_only_settings_the_bot_reads() -> None:
    names = env_names(read(ENV_EXAMPLE))

    assert names
    assert names <= SETTINGS_THE_BOT_READS


def test_the_tfvars_example_passes_only_settings_the_bot_reads() -> None:
    block = re.search(r"container_env\s*=\s*\{(.*?)\}", read(TFVARS_EXAMPLE), re.DOTALL)

    assert block
    assert env_names(block.group(1)) <= SETTINGS_THE_BOT_READS


def test_every_setting_the_host_may_pass_is_read_by_the_cli() -> None:
    cli = read(ROOT / "packages" / "bot" / "src" / "exam_bot" / "cli.py")

    for name in SETTINGS_THE_BOT_READS:
        assert f'"{name}"' in cli
