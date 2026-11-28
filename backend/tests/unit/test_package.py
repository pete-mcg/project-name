"""Tests for package metadata."""

import tomllib
from pathlib import Path

from project_name import __version__


def test_package_version__package_is_loaded__matches_project_metadata() -> None:
    """The runtime version matches the declared package version."""
    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"

    with pyproject.open("rb") as file:
        project = tomllib.load(file)["project"]

    assert __version__ == project["version"]
