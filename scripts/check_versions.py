"""
Check that the repository's toolchain version declarations agree.
Uses Python standard library only, so it can run in a minimal environment.
"""

import json
import re
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from functools import partial
from pathlib import Path

PIN = r"[0-9]+\.[0-9]+\.[0-9]+"
MINIMUM = r">=\s*([0-9]+(?:\.[0-9]+){0,2})"


def read_pin(text: str, _field: str) -> str:
    """Read a plain version file."""
    return text.strip()


@dataclass(frozen=True)
class Source:
    """A file and the field that holds a version declaration."""

    path: str
    field: str = ""
    extract: Callable[[str, str], str] = read_pin

    @property
    def location(self) -> str:
        """Label the declaration in error messages."""
        return f"{self.path} ({self.field})" if self.field else self.path


class Rule(Enum):
    """How the pinned version relates to another declaration."""

    EXACT = "match"
    MINIMUM = "satisfy"
    PYTHON_MINOR = "have its major.minor listed in"


@dataclass(frozen=True)
class Check:
    """Compare a full version pin with another declaration."""

    tool: str
    pin: Source
    other: Source
    rule: Rule = Rule.EXACT


def version_checks() -> tuple[Check, ...]:
    """List the version declarations that must agree."""
    node = Source("frontend/.node-version")
    python = Source("backend/.python-version")
    uv = docker_image("ghcr.io/astral-sh/uv")
    package = "frontend/package.json"
    workflow = ".github/workflows/ci.yml"
    return (
        Check("Node.js", node, docker_image("node", "-trixie-slim")),
        Check(
            "Node.js", node, Source(package, "engines.node", read_json), Rule.MINIMUM
        ),
        Check(
            "pnpm",
            Source(package, "packageManager", read_pnpm),
            docker_image("ghcr.io/pnpm/pnpm"),
        ),
        Check("Python", python, docker_image("python", "-slim-trixie")),
        Check(
            "Python",
            python,
            Source("backend/pyproject.toml", "project.requires-python", read_toml),
            Rule.MINIMUM,
        ),
        Check(
            "Python",
            python,
            Source(".sonarcloud.properties", "sonar.python.version", sonar_python),
            Rule.PYTHON_MINOR,
        ),
        Check("uv", uv, Source(workflow, "backend", workflow_uv)),
        Check("uv", uv, Source(workflow, "docs", workflow_uv)),
    )


def read_field(data: object, field: str) -> str:
    """Read a string at a dotted JSON or TOML field path."""
    for key in field.split("."):
        if not isinstance(data, dict) or key not in data:
            raise ValueError("field is missing")
        data = data[key]
    if not isinstance(data, str):
        raise TypeError("expected a string")
    return data


def read_json(text: str, field: str) -> str:
    """Read a field from JSON."""
    return read_field(json.loads(text), field)


def read_toml(text: str, field: str) -> str:
    """Read a field from TOML."""
    return read_field(tomllib.loads(text), field)


def read_pnpm(text: str, field: str) -> str:
    """Read the pnpm version from the package manager declaration."""
    value = read_json(text, field)
    if not value.startswith("pnpm@"):
        raise ValueError(f"expected pnpm@<version>, got {value!r}")
    return value.removeprefix("pnpm@")


def capture(pattern: str, text: str) -> str:
    """Read a declaration that must occur exactly once."""
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError("expected exactly one declaration in the usual format")
    return matches[0].strip()


def docker_tag(text: str, image: str, *, suffix: str) -> str:
    """Read the numeric version from a literal Docker image tag."""
    tag = rf"{re.escape(image)}:({PIN}){re.escape(suffix)}"
    return capture(rf"^FROM[ \t]+{tag}(?:@sha256:[0-9a-f]+)?(?=[ \t]|$)", text)


def docker_image(image: str, suffix: str = "") -> Source:
    """Declare a Docker image and its expected tag suffix."""
    return Source("Dockerfile", image, partial(docker_tag, suffix=suffix))


def yaml_block(text: str, key: str, indent: int) -> str:
    """Read an indented mapping block in this workflow's layout."""
    prefix = " " * indent
    heading = re.compile(rf"{prefix}{re.escape(key)}:[ \t]*(?:#.*)?")
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if heading.fullmatch(line)]
    if len(starts) != 1:
        raise ValueError(f"expected exactly one {key} block")

    block = []
    for line in lines[starts[0] + 1 :]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(prefix + " "):
            break
        block.append(line)
    return "\n".join(block)


def workflow_uv(text: str, job: str) -> str:
    """Read the uv version from this job's setup-uv step."""
    jobs = yaml_block(text, "jobs", 0)
    job_block = yaml_block(jobs, job, 2)
    steps = yaml_block(job_block, "steps", 4)
    setup_steps = [
        step
        for step in re.split(r"^ {6}- ", steps, flags=re.MULTILINE)
        if re.search(r"^(?: {8})?uses: +[\"']?astral-sh/setup-uv@", step, re.MULTILINE)
    ]
    if len(setup_steps) != 1:
        raise ValueError("expected exactly one astral-sh/setup-uv step")
    inputs = yaml_block(setup_steps[0], "with", 8)
    return capture(r"^ {10}version:[ \t]*([^#\n]+)", inputs).strip("\"'")


def sonar_python(text: str, field: str) -> str:
    """Read the declared Python versions from SonarCloud properties."""
    return capture(rf"^{re.escape(field)}[ \t]*=[ \t]*([^\n]+)", text)


def read_source(root: Path, source: Source) -> str:
    """Read a declaration and include its location in any input error."""
    try:
        text = (root / source.path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise ValueError(f"cannot read {source.location}: {error}") from error
    try:
        return source.extract(text, source.field)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{source.location}: {error}") from error


def version_parts(version: str) -> tuple[int, ...]:
    """Split a numeric version for comparisons."""
    return tuple(int(part) for part in version.split("."))


def agrees(pin: str, value: str, rule: Rule) -> bool:
    """Apply the comparison to the two declarations."""
    if rule is Rule.MINIMUM:
        minimum = re.fullmatch(MINIMUM, value)
        if minimum is None:
            raise ValueError(f"expected a single >= minimum, got {value!r}")
        floor = version_parts(minimum[1])
        return version_parts(pin)[: len(floor)] >= floor
    if rule is Rule.PYTHON_MINOR:
        major, minor, _patch = pin.split(".")
        return f"{major}.{minor}" in [part.strip() for part in value.split(",")]
    return pin == value


def check_version(root: Path, check: Check) -> str | None:
    """Explain a version mismatch or invalid declaration."""
    try:
        pin = read_source(root, check.pin)
        value = read_source(root, check.other)
    except ValueError as error:
        return f"{check.tool}: {error}"

    if not re.fullmatch(PIN, pin):
        return (
            f"{check.tool}: {check.pin.location} needs a full version pin, got {pin!r}"
        )

    try:
        matches = agrees(pin, value, check.rule)
    except ValueError as error:
        return f"{check.tool}: {check.other.location}: {error}"
    if matches:
        return None
    return (
        f"{check.tool}: {check.pin.location} pins {pin}, which must {check.rule.value} "
        f"{check.other.location} ({value!r})"
    )


def main() -> int:
    """Report every mismatch and return the process exit status."""
    root = Path(__file__).resolve().parent.parent
    errors = []
    for check in version_checks():
        error = check_version(root, check)
        if error and error not in errors:
            errors.append(error)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Toolchain versions are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
