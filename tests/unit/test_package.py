"""Tests for package metadata."""

from importlib.metadata import version

from project_name import __version__


def test_package_version__installed__matches_distribution_metadata() -> None:
    """The public version agrees with the installed distribution."""
    assert __version__ == version("project-name")
