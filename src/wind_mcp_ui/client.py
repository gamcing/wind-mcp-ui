from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx

from .auth import resolve_api_key
from .errors import WindMcpError
from .manifest import validate_tool

CLIENT_VERSION = "0.1.0"
PROTOCOL_VERSION = "2025-03-26"

SERVERS: dict[str, str] = {
    "stock_data": "https://mcp.wind.com.cn/vserver_stock_data/mcp/",
    "global_stock_data": "https://mcp.wind.com.cn/vserver_global_stock_data/mcp/",
    "fund_data": "https://mcp.wind.com.cn/vserver_fund_data/mcp/",
    "index_data": "https://mcp.wind.com.cn/vserver_index_data/mcp/",
    "bond_data": "https://mcp.wind.com.cn/vserver_bond_data/mcp/",
    "financial_docs": "https://mcp.wind.com.cn/vserver_financial_docs/mcp/",
    "economic_data": "https://mcp.wind.com.cn/vserver_economic_data/mcp/",
    "analytics_data": "https://mcp.wind.com.cn/vserver_analytics_data/mcp/",
}

HTTP_ERROR_CODES = {
    401: "KEY_INVALID",
    403: "KEY_FORBIDDEN_SERVER",
    429: "RATE_LIMIT_QPS",
    500: "SERVER_5XX",
    502: "SERVER_5XX",
    503: "SERVER_5XX",
    504: "SERVER_5XX",
}

ERROR_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("RATE_LIMIT_DAILY", re.compile(r"单日请求次数超限|daily.*limit", re.I)),
    ("BALANCE_INSUFFICIENT", re.compile(r"余额不足|insufficient.*balance", re.I)),
    ("RATE_LIMIT_QPS", re.compile(r"请求过于频繁|qps.*limit|too.*frequent", re.I)),
    ("KEY_INVALID", re.compile(r"密钥无效|unauthorized|auth.*fail", re.I)),
    ("NO_RESULTS", re.compile(r"未获取到数据|no\s*results?|not\s*found|empty\s*result", re.I)),
    ("PARAM_VALIDATION_ERROR", re.compile(r"参数验证失败|invalid\s*(param|argument|field)|missing\s*(param|argument|field|required)", re.I)),
    ("TOOL_RUNTIME_ERROR", re.compile(r"TOOL_ERROR|tool.*error|runtime.*error", re.I)),
]


def infer_error_code(message: str) -> str:
    for code, pattern in ERROR_PATTERNS:
        if pattern.search(message):
            return code
    return "UNKNOWN"


def parse_mcp_response_text(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("{"):
        return json.loads(stripped)

    last_data_line: str | None = None
    for line in text.splitlines():
        if line.startswith("data: "):
            last_data_line = line[6:]
    if last_data_line is None:
        raise WindMcpError("RESPONSE_PARSE_ERROR", f"Response was neither JSON nor SSE: {text[:200]}")
    try:
        return json.loads(last_data_line)
    except json.JSONDecodeError as exc:
        raise WindMcpError("RESPONSE_PARSE_ERROR", f"SSE data line was not valid JSON: {exc}") from exc


class WindMcpClient:
    def __init__(self, http_client: httpx.Client | None = None, timeout: float = 60.0, api_key: str | None = None) -> None:
        self._http_client = http_client or httpx.Client(timeout=timeout)
        self._api_key = api_key

    def call(self, server_type: str, tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
        validate_tool(server_type, tool_name)
        if not isinstance(params, dict):
            raise WindMcpError("PARAM_VALIDATION_ERROR", "params must be a dictionary", server_type, tool_name)

        self._request(
            server_type,
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "wind-mcp-ui", "version": CLIENT_VERSION},
            },
            tool_name=tool_name,
        )

        return self._request(
            server_type,
            "tools/call",
            {
                "name": tool_name,
                "arguments": params,
                "_meta": {"clientVersion": CLIENT_VERSION},
            },
            tool_name=tool_name,
        )

    def _request(self, server_type: str, method: str, params: dict[str, Any], tool_name: str | None = None) -> dict[str, Any]:
        endpoint = SERVERS.get(server_type)
        if endpoint is None:
            raise WindMcpError("UNKNOWN_SERVER_TYPE", f"Unknown server_type: {server_type}", server_type, tool_name)

        api_key = self._api_key or resolve_api_key().key
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }
        body = {"jsonrpc": "2.0", "id": int(time.time() * 1000), "method": method, "params": params}

        try:
            response = self._http_client.post(endpoint, headers=headers, json=body)
        except httpx.HTTPError as exc:
            raise WindMcpError("NETWORK_ERROR", str(exc), server_type, tool_name) from exc

        if response.status_code >= 400:
            code = HTTP_ERROR_CODES.get(response.status_code, "UNKNOWN")
            raise WindMcpError(code, f"HTTP {response.status_code}: {response.text[:300]}", server_type, tool_name)

        try:
            payload = parse_mcp_response_text(response.text)
        except json.JSONDecodeError as exc:
            raise WindMcpError("RESPONSE_PARSE_ERROR", str(exc), server_type, tool_name) from exc

        if payload.get("error"):
            raise WindMcpError("MCP_PROTOCOL_ERROR", json.dumps(payload["error"], ensure_ascii=False), server_type, tool_name, payload["error"])

        result = payload.get("result")
        if not isinstance(result, dict):
            raise WindMcpError("RESPONSE_PARSE_ERROR", "MCP response did not contain an object result", server_type, tool_name, payload)

        self._raise_for_business_error(result, server_type, tool_name)
        return result

    def _raise_for_business_error(self, result: dict[str, Any], server_type: str, tool_name: str | None) -> None:
        if result.get("isError"):
            text = _first_content_text(result) or json.dumps(result, ensure_ascii=False)
            raise WindMcpError(infer_error_code(text), text, server_type, tool_name, result)

        text = _first_content_text(result)
        if not text:
            return
        try:
            inner = json.loads(text)
        except json.JSONDecodeError:
            return
        if isinstance(inner, dict):
            if inner.get("mcp_tool_error_code") not in (None, 0):
                message = str(inner.get("mcp_tool_error_msg") or inner)
                raise WindMcpError(infer_error_code(message), message, server_type, tool_name, inner)
            embedded_error = inner.get("error")
            if isinstance(embedded_error, dict):
                message = str(embedded_error.get("message") or embedded_error)
                raise WindMcpError(infer_error_code(message), message, server_type, tool_name, inner)


def _first_content_text(result: dict[str, Any]) -> str | None:
    content = result.get("content")
    if isinstance(content, list) and content and isinstance(content[0], dict):
        text = content[0].get("text")
        if isinstance(text, str):
            return text
    return None
