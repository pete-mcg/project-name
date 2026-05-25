"""Export the FastAPI OpenAPI schema for the documentation site."""

from __future__ import annotations

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_SRC = REPO_ROOT / "backend" / "src"
OUTPUT_PATH = REPO_ROOT / "docs" / "reference" / "openapi.json"

sys.path.insert(0, str(BACKEND_SRC))

from local_rag.main import create_app  # noqa: E402


def main() -> None:
    """Write the current API contract as stable, sorted JSON."""
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema = create_app().openapi()
    OUTPUT_PATH.write_text(
        json.dumps(schema, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
