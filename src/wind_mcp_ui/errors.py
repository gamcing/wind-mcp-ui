from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class WindMcpError(Exception):
    code: str
    message: str
    server_type: str | None = None
    tool_name: str | None = None
    details: Any = None

    def __str__(self) -> str:
        location = ""
        if self.server_type or self.tool_name:
            location = f" server_type={self.server_type!r} tool_name={self.tool_name!r}"
        return f"{self.code}: {self.message}{location}"
