from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .errors import WindMcpError

REFERENCE_MANIFEST = Path(__file__).resolve().parents[2] / "reference" / "wind-skills" / "skills" / "wind-mcp-skill" / "references" / "tool-manifest.json"


@lru_cache(maxsize=1)
def load_tool_manifest(path: str | Path | None = None) -> dict[str, list[str]]:
    manifest_path = Path(path) if path is not None else REFERENCE_MANIFEST
    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise WindMcpError("TOOL_MANIFEST_INVALID", f"Cannot read tool manifest at {manifest_path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise WindMcpError("TOOL_MANIFEST_INVALID", f"Tool manifest is not valid JSON: {exc}") from exc

    if not isinstance(raw, dict):
        raise WindMcpError("TOOL_MANIFEST_INVALID", "Tool manifest top level must be an object")

    manifest: dict[str, list[str]] = {}
    for server_type, tools in raw.items():
        if not isinstance(server_type, str) or not isinstance(tools, list) or not all(isinstance(tool, str) for tool in tools):
            raise WindMcpError("TOOL_MANIFEST_INVALID", f"Invalid manifest entry for {server_type!r}")
        manifest[server_type] = tools
    return manifest


def available_servers() -> list[str]:
    return sorted(load_tool_manifest().keys())


def tools_for_server(server_type: str) -> list[str]:
    manifest = load_tool_manifest()
    if server_type not in manifest:
        raise WindMcpError("UNKNOWN_SERVER_TYPE", f"Unknown server_type: {server_type}", server_type=server_type)
    return list(manifest[server_type])


def validate_tool(server_type: str, tool_name: str) -> None:
    tools = tools_for_server(server_type)
    if tool_name not in tools:
        raise WindMcpError(
            "UNKNOWN_TOOL_NAME",
            f"Tool {tool_name!r} does not belong to server_type {server_type!r}",
            server_type=server_type,
            tool_name=tool_name,
            details={"available_tools": tools},
        )
