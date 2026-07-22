#!/usr/bin/env python3
"""
Benchmark the project's non-test CI checks.
Run it from the repository root:
python scripts/benchmark_ci.py 5
"""

from __future__ import annotations

import argparse
import shutil
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Check:
    """A command to benchmark from a directory in the repository."""

    name: str
    command: tuple[str, ...]
    directory: str = "."


# Add or remove checks here. Tests and the Docker build are intentionally omitted.
CHECKS = (
    Check("Ruff lint", ("uv", "run", "ruff", "check", "."), "backend"),
    Check(
        "Ruff format",
        ("uv", "run", "ruff", "format", "--check", "."),
        "backend",
    ),
    Check("Deptry dependencies", ("uv", "run", "deptry", "src"), "backend"),
    Check("Import Linter", ("uv", "run", "lint-imports"), "backend"),
    Check("Pyrefly types", ("uv", "run", "pyrefly", "check"), "backend"),
    Check("Oxlint", ("npm", "run", "lint"), "frontend"),
    Check("ESLint naming", ("npm", "run", "lint:naming"), "frontend"),
    Check("Oxfmt", ("npm", "run", "format:check"), "frontend"),
    Check("Knip dependencies", ("npm", "run", "lint:deps"), "frontend"),
    Check("Steiger architecture", ("npm", "run", "lint:fsd"), "frontend"),
    Check("Frontend build", ("npm", "run", "build"), "frontend"),
    Check(
        "Documentation build",
        ("uv", "run", "--project", "backend", "zensical", "build", "--strict"),
    ),
)


def positive_integer(value: str) -> int:
    """Parse a positive integer command-line argument."""
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("number of runs must be at least 1")
    return number


def run_check(check: Check) -> float:
    """Run one check and return its duration in seconds."""
    executable = shutil.which(check.command[0])
    if executable is None:
        raise OSError(f"command not found: {check.command[0]}")

    started_at = time.perf_counter()
    result = subprocess.run(
        (executable, *check.command[1:]),
        cwd=REPOSITORY_ROOT / check.directory,
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    duration = time.perf_counter() - started_at

    if result.returncode != 0:
        if result.stdout:
            print(result.stdout, file=sys.stderr, end="")
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        raise RuntimeError(f"{check.name} failed with exit code {result.returncode}")

    return duration


def print_results(results: dict[str, list[float]]) -> None:
    """Print aggregate timing results as a table."""
    name_width = max(len("Check"), *(len(name) for name in results))
    rule = f"+-{'-' * name_width}-+----------+----------+----------+"

    print(f"\n{rule}")
    print(
        f"| {'Check':<{name_width}} | {'Median':>8} | "
        f"{'Average':>8} | {'Std dev':>8} |"
    )
    print(rule)
    for name, durations in results.items():
        print(
            f"| {name:<{name_width}} | {statistics.median(durations):>7.3f}s | "
            f"{statistics.mean(durations):>7.3f}s | "
            f"{statistics.pstdev(durations):>7.3f}s |"
        )
    print(rule)


def main() -> int:
    """Run every configured check and report its timing statistics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=positive_integer, help="number of times to run each check")
    args = parser.parse_args()

    results: dict[str, list[float]] = {}
    for check in CHECKS:
        results[check.name] = []
        for run_number in range(1, args.runs + 1):
            print(f"[{run_number}/{args.runs}] {check.name}...", flush=True)
            try:
                duration = run_check(check)
            except (OSError, RuntimeError) as error:
                print(f"Error: {error}", file=sys.stderr)
                return 1
            results[check.name].append(duration)

    print_results(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
