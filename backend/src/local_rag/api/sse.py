"""Server-sent events formatting utilities."""

import json
from typing import Any

from pydantic import BaseModel


def format_sse(event: str, payload: BaseModel | dict[str, Any]) -> str:
    """Format a payload as a server-sent event string."""
    data = (
        payload.model_dump(by_alias=True, mode="json")
        if isinstance(payload, BaseModel)
        else payload
    )
    encoded = json.dumps(data, separators=(",", ":"))
    return f"event: {event}\ndata: {encoded}\n\n"
