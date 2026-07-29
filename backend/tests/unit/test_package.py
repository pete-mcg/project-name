"""Tests for package metadata."""

from project_name import __version__


def test_package_version__package_is_loaded__matches_initial_version() -> None:
    """The package reports the template's initial version."""
    assert __version__ == "0.1.0"
