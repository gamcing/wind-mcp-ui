# Wind MCP Python Client Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python Wind MCP client package with raw and helper APIs, plus Streamlit and xlwings demos.

**Architecture:** Implement a direct HTTP JSON-RPC client that mirrors the reference Wind MCP skill contract. Keep authentication, manifest validation, transport/error handling, helper functions, and result normalization in separate focused modules. Demos consume the package and never embed credentials.

**Tech Stack:** Python 3.10+, `httpx`, `python-dotenv`, optional `pandas`, optional `streamlit`, optional `xlwings`, `pytest`.

---

## File map

- Create `pyproject.toml`: package metadata, dependencies, optional extras, pytest config.
- Create `.gitignore`: ignore `.env`, caches, build outputs, and Excel temp files.
- Create `.env.example`: safe local key template without a real key.
- Create `src/wind_mcp_ui/__init__.py`: public exports.
- Create `src/wind_mcp_ui/errors.py`: structured exception and stable error codes.
- Create `src/wind_mcp_ui/manifest.py`: load reference manifest and validate server/tool combinations.
- Create `src/wind_mcp_ui/auth.py`: resolve API key from env, root `.env`, or global Wind config.
- Create `src/wind_mcp_ui/client.py`: endpoint registry, MCP initialize + tools/call, SSE/plain JSON parsing, error mapping.
- Create `src/wind_mcp_ui/normalize.py`: parse MCP content and convert it into JSON/table-friendly shapes.
- Create `src/wind_mcp_ui/helpers.py`: small wrappers for price indicators, K-line data, and financial news.
- Create `demo/streamlit_app.py`: generic Wind MCP explorer.
- Create `demo/xlwings_demo.py`: Excel-friendly wrapper functions.
- Create tests under `tests/` for local behavior without real Wind calls.
- Modify `CLAUDE.md`: add actual install/test/run commands after implementation.

Because `D:\vibe_coding\wind-mcp-ui` is not currently a git repository, checkpoint steps verify file state but do not commit. If a future worker initializes git, they may replace checkpoint steps with normal commits.

---

### Task 1: Scaffold package metadata and safe local config

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `src/wind_mcp_ui/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write packaging and config files**

Create `pyproject.toml` with this content:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "wind-mcp-ui"
version = "0.1.0"
description = "Python client and demos for Wind MCP data access"
requires-python = ">=3.10"
dependencies = [
  "httpx>=0.27",
  "python-dotenv>=1.0",
]

[project.optional-dependencies]
data = ["pandas>=2.0"]
streamlit = ["streamlit>=1.35", "pandas>=2.0"]
excel = ["xlwings>=0.31", "pandas>=2.0"]
dev = ["pytest>=8.0", "pytest-httpx>=0.30", "pandas>=2.0"]
all = ["streamlit>=1.35", "xlwings>=0.31", "pandas>=2.0", "pytest>=8.0", "pytest-httpx>=0.30"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

Create `.gitignore` with this content:

```gitignore
.env
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.coverage
htmlcov/
build/
dist/
*.egg-info/
~$*.xlsx
*.xlsm.tmp
```

Create `.env.example` with this content:

```dotenv
WIND_API_KEY=ak_your_key_here
```

Create `src/wind_mcp_ui/__init__.py` with this content:

```python
from .client import WindMcpClient
from .errors import WindMcpError
from .helpers import get_financial_news, get_kline, get_price_indicators
from .manifest import load_tool_manifest, validate_tool

__all__ = [
    "WindMcpClient",
    "WindMcpError",
    "get_financial_news",
    "get_kline",
    "get_price_indicators",
    "load_tool_manifest",
    "validate_tool",
]
```

Create `tests/conftest.py` with this content:

```python
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
```

- [ ] **Step 2: Install the package in editable mode**

Run:

```bash
python -m pip install -e ".[dev,streamlit,excel]"
```

Expected: package installs without errors.

- [ ] **Step 3: Verify Python can import the package name after later modules exist**

Run after Task 2 creates dependent modules:

```bash
python -c "import wind_mcp_ui; print(wind_mcp_ui.__all__)"
```

Expected: prints the exported names.

- [ ] **Step 4: Checkpoint**

Run:

```bash
git status --short
```

Expected in the current environment: `fatal: not a git repository`. This confirms no commit is possible here.

---

### Task 2: Add structured errors and manifest validation

**Files:**
- Create: `src/wind_mcp_ui/errors.py`
- Create: `src/wind_mcp_ui/manifest.py`
- Create: `tests/test_manifest.py`

- [ ] **Step 1: Write failing manifest tests**

Create `tests/test_manifest.py` with this content:

```python
import pytest

from wind_mcp_ui.errors import WindMcpError
from wind_mcp_ui.manifest import available_servers, load_tool_manifest, tools_for_server, validate_tool


def test_load_tool_manifest_contains_reference_domains():
    manifest = load_tool_manifest()

    assert "stock_data" in manifest
    assert "financial_docs" in manifest
    assert "get_stock_price_indicators" in manifest["stock_data"]
    assert "get_financial_news" in manifest["financial_docs"]


def test_available_servers_returns_sorted_server_names():
    servers = available_servers()

    assert servers == sorted(servers)
    assert "analytics_data" in servers
    assert "stock_data" in servers


def test_tools_for_server_returns_manifest_tools():
    tools = tools_for_server("fund_data")

    assert "get_fund_kline" in tools
    assert "get_fund_price_indicators" in tools


def test_validate_tool_accepts_valid_pair():
    validate_tool("stock_data", "get_stock_kline")


def test_validate_tool_rejects_unknown_server():
    with pytest.raises(WindMcpError) as exc_info:
        validate_tool("bad_server", "get_stock_kline")

    assert exc_info.value.code == "UNKNOWN_SERVER_TYPE"
    assert "bad_server" in exc_info.value.message


def test_validate_tool_rejects_tool_from_wrong_server():
    with pytest.raises(WindMcpError) as exc_info:
        validate_tool("stock_data", "get_financial_news")

    assert exc_info.value.code == "UNKNOWN_TOOL_NAME"
    assert exc_info.value.server_type == "stock_data"
    assert exc_info.value.tool_name == "get_financial_news"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest tests/test_manifest.py -v
```

Expected: FAIL because `wind_mcp_ui.errors` and `wind_mcp_ui.manifest` do not exist yet.

- [ ] **Step 3: Implement errors**

Create `src/wind_mcp_ui/errors.py` with this content:

```python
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
```

- [ ] **Step 4: Implement manifest loading and validation**

Create `src/wind_mcp_ui/manifest.py` with this content:

```python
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
```

- [ ] **Step 5: Run manifest tests**

Run:

```bash
pytest tests/test_manifest.py -v
```

Expected: all tests PASS.

---

### Task 3: Add API key resolution

**Files:**
- Create: `src/wind_mcp_ui/auth.py`
- Create: `tests/test_auth.py`

- [ ] **Step 1: Write failing auth tests**

Create `tests/test_auth.py` with this content:

```python
from pathlib import Path

import pytest

from wind_mcp_ui.auth import ApiKeyInfo, mask_key, resolve_api_key
from wind_mcp_ui.errors import WindMcpError


def test_mask_key_hides_middle_characters():
    assert mask_key("ak_1234567890") == "ak_1***7890"
    assert mask_key("short") == "***"


def test_resolve_api_key_prefers_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("WIND_API_KEY", "ak_from_env")
    project_env = tmp_path / ".env"
    project_env.write_text("WIND_API_KEY=ak_from_project\n", encoding="utf-8")

    info = resolve_api_key(project_root=tmp_path, global_config=tmp_path / "missing")

    assert info == ApiKeyInfo(key="ak_from_env", source="environment", path=None)


def test_resolve_api_key_reads_project_env(monkeypatch, tmp_path):
    monkeypatch.delenv("WIND_API_KEY", raising=False)
    project_env = tmp_path / ".env"
    project_env.write_text("WIND_API_KEY=ak_from_project\n", encoding="utf-8")

    info = resolve_api_key(project_root=tmp_path, global_config=tmp_path / "missing")

    assert info.key == "ak_from_project"
    assert info.source == "project_env"
    assert info.path == project_env


def test_resolve_api_key_reads_global_config(monkeypatch, tmp_path):
    monkeypatch.delenv("WIND_API_KEY", raising=False)
    global_config = tmp_path / "config"
    global_config.write_text("export WIND_API_KEY=ak_from_global\n", encoding="utf-8")

    info = resolve_api_key(project_root=tmp_path, global_config=global_config)

    assert info.key == "ak_from_global"
    assert info.source == "global_config"
    assert info.path == global_config


def test_resolve_api_key_raises_when_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("WIND_API_KEY", raising=False)

    with pytest.raises(WindMcpError) as exc_info:
        resolve_api_key(project_root=tmp_path, global_config=tmp_path / "missing")

    assert exc_info.value.code == "KEY_MISSING"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest tests/test_auth.py -v
```

Expected: FAIL because `wind_mcp_ui.auth` does not exist yet.

- [ ] **Step 3: Implement auth resolution**

Create `src/wind_mcp_ui/auth.py` with this content:

```python
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

from .errors import WindMcpError


@dataclass(frozen=True, slots=True)
class ApiKeyInfo:
    key: str
    source: str
    path: Path | None = None


def project_root_from_package() -> Path:
    return Path(__file__).resolve().parents[2]


def default_global_config() -> Path:
    return Path.home() / ".wind-aifinmarket" / "config"


def mask_key(key: str | None) -> str:
    if not key or len(key) < 8:
        return "***"
    return f"{key[:4]}***{key[-4:]}"


def _read_dotenv_key(path: Path) -> str | None:
    if not path.exists():
        return None
    values = dotenv_values(path)
    value = values.get("WIND_API_KEY")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def resolve_api_key(project_root: str | Path | None = None, global_config: str | Path | None = None) -> ApiKeyInfo:
    env_key = os.getenv("WIND_API_KEY")
    if env_key:
        return ApiKeyInfo(key=env_key, source="environment")

    root = Path(project_root) if project_root is not None else project_root_from_package()
    project_env = root / ".env"
    project_key = _read_dotenv_key(project_env)
    if project_key:
        return ApiKeyInfo(key=project_key, source="project_env", path=project_env)

    global_path = Path(global_config) if global_config is not None else default_global_config()
    global_key = _read_dotenv_key(global_path)
    if global_key:
        return ApiKeyInfo(key=global_key, source="global_config", path=global_path)

    raise WindMcpError(
        "KEY_MISSING",
        "WIND_API_KEY was not found in the environment, project .env, or ~/.wind-aifinmarket/config",
    )
```

- [ ] **Step 4: Run auth tests**

Run:

```bash
pytest tests/test_auth.py -v
```

Expected: all tests PASS.

---

### Task 4: Implement Wind MCP transport and parsing

**Files:**
- Create: `src/wind_mcp_ui/client.py`
- Create: `tests/test_client.py`

- [ ] **Step 1: Write failing client tests**

Create `tests/test_client.py` with this content:

```python
import json

import httpx
import pytest

from wind_mcp_ui.client import WindMcpClient, parse_mcp_response_text
from wind_mcp_ui.errors import WindMcpError


def test_parse_plain_json_response():
    payload = parse_mcp_response_text('{"jsonrpc":"2.0","result":{"content":[{"text":"ok"}]}}')

    assert payload["result"]["content"][0]["text"] == "ok"


def test_parse_sse_response_uses_last_data_line():
    text = 'event: message\ndata: {"jsonrpc":"2.0","result":{"value":1}}\n\ndata: {"jsonrpc":"2.0","result":{"value":2}}\n'

    payload = parse_mcp_response_text(text)

    assert payload["result"]["value"] == 2


def test_call_sends_initialize_then_tool_call(monkeypatch):
    monkeypatch.setenv("WIND_API_KEY", "ak_test")
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        requests.append(body)
        return httpx.Response(200, json={"jsonrpc": "2.0", "result": {"content": [{"text": "{\"rows\":[1]}"}]}})

    client = WindMcpClient(http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    result = client.call("stock_data", "get_stock_quote", {"windcode": "600519.SH"})

    assert result["content"][0]["text"] == '{"rows":[1]}'
    assert requests[0]["method"] == "initialize"
    assert requests[1]["method"] == "tools/call"
    assert requests[1]["params"]["name"] == "get_stock_quote"
    assert requests[1]["params"]["arguments"] == {"windcode": "600519.SH"}


def test_call_rejects_non_dict_params(monkeypatch):
    monkeypatch.setenv("WIND_API_KEY", "ak_test")
    client = WindMcpClient(http_client=httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={}))))

    with pytest.raises(WindMcpError) as exc_info:
        client.call("stock_data", "get_stock_quote", ["bad"])

    assert exc_info.value.code == "PARAM_VALIDATION_ERROR"


def test_http_status_maps_to_error(monkeypatch):
    monkeypatch.setenv("WIND_API_KEY", "ak_test")
    client = WindMcpClient(http_client=httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(429, text="too frequent"))))

    with pytest.raises(WindMcpError) as exc_info:
        client.call("stock_data", "get_stock_quote", {"windcode": "600519.SH"})

    assert exc_info.value.code == "RATE_LIMIT_QPS"


def test_result_is_error_maps_to_no_results(monkeypatch):
    monkeypatch.setenv("WIND_API_KEY", "ak_test")

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if body["method"] == "initialize":
            return httpx.Response(200, json={"jsonrpc": "2.0", "result": {}})
        return httpx.Response(200, json={"jsonrpc": "2.0", "result": {"isError": True, "content": [{"text": "no results found"}]}})

    client = WindMcpClient(http_client=httpx.Client(transport=httpx.MockTransport(handler)))

    with pytest.raises(WindMcpError) as exc_info:
        client.call("stock_data", "get_stock_quote", {"windcode": "600519.SH"})

    assert exc_info.value.code == "NO_RESULTS"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest tests/test_client.py -v
```

Expected: FAIL because `wind_mcp_ui.client` does not exist yet.

- [ ] **Step 3: Implement client transport**

Create `src/wind_mcp_ui/client.py` with this content:

```python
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
    def __init__(self, http_client: httpx.Client | None = None, timeout: float = 60.0) -> None:
        self._http_client = http_client or httpx.Client(timeout=timeout)

    def call(self, server_type: str, tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
        validate_tool(server_type, tool_name)
        if not isinstance(params, dict):
            raise WindMcpError("PARAM_VALIDATION_ERROR", "params must be a dictionary", server_type, tool_name)

        self._request(server_type, "initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "wind-mcp-ui", "version": CLIENT_VERSION},
        }, tool_name=tool_name)

        return self._request(server_type, "tools/call", {
            "name": tool_name,
            "arguments": params,
            "_meta": {"clientVersion": CLIENT_VERSION},
        }, tool_name=tool_name)

    def _request(self, server_type: str, method: str, params: dict[str, Any], tool_name: str | None = None) -> dict[str, Any]:
        endpoint = SERVERS.get(server_type)
        if endpoint is None:
            raise WindMcpError("UNKNOWN_SERVER_TYPE", f"Unknown server_type: {server_type}", server_type, tool_name)

        api_key = resolve_api_key().key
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
```

- [ ] **Step 4: Run client tests**

Run:

```bash
pytest tests/test_client.py -v
```

Expected: all tests PASS.

---

### Task 5: Add normalization and helper APIs

**Files:**
- Create: `src/wind_mcp_ui/normalize.py`
- Create: `src/wind_mcp_ui/helpers.py`
- Create: `tests/test_normalize_helpers.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_normalize_helpers.py` with this content:

```python
from wind_mcp_ui.helpers import get_financial_news, get_kline, get_price_indicators
from wind_mcp_ui.normalize import result_to_records, result_to_table, result_to_text_or_json


class FakeClient:
    def __init__(self):
        self.calls = []

    def call(self, server_type, tool_name, params):
        self.calls.append((server_type, tool_name, params))
        return {"content": [{"text": "{\"data\":[{\"a\":1,\"b\":2}]}"}]}


def test_result_to_text_or_json_parses_content_text_json():
    result = {"content": [{"text": "{\"rows\":[{\"x\":1}]}"}]}

    assert result_to_text_or_json(result) == {"rows": [{"x": 1}]}


def test_result_to_text_or_json_preserves_plain_text():
    result = {"content": [{"text": "plain text"}]}

    assert result_to_text_or_json(result) == "plain text"


def test_result_to_records_extracts_nested_data_list():
    result = {"content": [{"text": "{\"data\":[{\"a\":1}]}"}]}

    assert result_to_records(result) == [{"a": 1}]


def test_result_to_table_converts_records_to_2d_array():
    result = {"content": [{"text": "{\"data\":[{\"a\":1,\"b\":2}]}"}]}

    assert result_to_table(result) == [["a", "b"], [1, 2]]


def test_helpers_call_expected_tools():
    client = FakeClient()

    get_price_indicators(client, "stock_data", "600519.SH", "中文简称,最新成交价")
    get_kline(client, "fund_data", "588200.SH", "20260401", "20260430", period="10")
    get_financial_news(client, "美联储利率政策", top_k=3)

    assert client.calls[0] == ("stock_data", "get_stock_price_indicators", {"windcode": "600519.SH", "indexes": "中文简称,最新成交价"})
    assert client.calls[1] == ("fund_data", "get_fund_kline", {"windcode": "588200.SH", "begin_date": "20260401", "end_date": "20260430", "period": "10"})
    assert client.calls[2] == ("financial_docs", "get_financial_news", {"query": "美联储利率政策", "top_k": 3})
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest tests/test_normalize_helpers.py -v
```

Expected: FAIL because modules do not exist yet.

- [ ] **Step 3: Implement normalization**

Create `src/wind_mcp_ui/normalize.py` with this content:

```python
from __future__ import annotations

import json
from typing import Any


def result_to_text_or_json(result: dict[str, Any]) -> Any:
    text = _content_text(result)
    if text is None:
        return result
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def result_to_records(result: dict[str, Any]) -> list[dict[str, Any]]:
    parsed = result_to_text_or_json(result)
    if isinstance(parsed, list):
        return [row for row in parsed if isinstance(row, dict)]
    if isinstance(parsed, dict):
        for key in ("data", "rows", "result", "items"):
            value = parsed.get(key)
            if isinstance(value, list):
                return [row for row in value if isinstance(row, dict)]
        return [parsed]
    return [{"value": parsed}]


def result_to_table(result: dict[str, Any]) -> list[list[Any]]:
    records = result_to_records(result)
    if not records:
        return []
    headers = list(dict.fromkeys(key for row in records for key in row.keys()))
    return [headers] + [[row.get(header, "") for header in headers] for row in records]


def result_to_dataframe(result: dict[str, Any]):
    import pandas as pd

    return pd.DataFrame(result_to_records(result))


def _content_text(result: dict[str, Any]) -> str | None:
    content = result.get("content")
    if isinstance(content, list) and content and isinstance(content[0], dict):
        text = content[0].get("text")
        if isinstance(text, str):
            return text
    return None
```

- [ ] **Step 4: Implement helpers**

Create `src/wind_mcp_ui/helpers.py` with this content:

```python
from __future__ import annotations

from typing import Any

PRICE_TOOLS = {
    "stock_data": "get_stock_price_indicators",
    "global_stock_data": "get_global_stock_price_indicators",
    "fund_data": "get_fund_price_indicators",
    "index_data": "get_index_price_indicators",
}

KLINE_TOOLS = {
    "stock_data": "get_stock_kline",
    "global_stock_data": "get_global_stock_kline",
    "fund_data": "get_fund_kline",
    "index_data": "get_index_kline",
}


def get_price_indicators(client: Any, server_type: str, windcode: str, indexes: str) -> dict[str, Any]:
    return client.call(server_type, PRICE_TOOLS[server_type], {"windcode": windcode, "indexes": indexes})


def get_kline(client: Any, server_type: str, windcode: str, begin_date: str, end_date: str, **options: Any) -> dict[str, Any]:
    params = {"windcode": windcode, "begin_date": begin_date, "end_date": end_date}
    params.update({key: value for key, value in options.items() if value is not None})
    return client.call(server_type, KLINE_TOOLS[server_type], params)


def get_financial_news(client: Any, query: str, top_k: int = 3) -> dict[str, Any]:
    return client.call("financial_docs", "get_financial_news", {"query": query, "top_k": top_k})
```

- [ ] **Step 5: Run normalization/helper tests**

Run:

```bash
pytest tests/test_normalize_helpers.py -v
```

Expected: all tests PASS.

---

### Task 6: Add Streamlit and xlwings demos

**Files:**
- Create: `demo/streamlit_app.py`
- Create: `demo/xlwings_demo.py`
- Create: `tests/test_demo_imports.py`

- [ ] **Step 1: Write import smoke tests**

Create `tests/test_demo_imports.py` with this content:

```python
import importlib.util
from pathlib import Path


def test_streamlit_demo_file_exists():
    assert Path("demo/streamlit_app.py").exists()


def test_xlwings_demo_file_exists():
    assert Path("demo/xlwings_demo.py").exists()


def test_xlwings_demo_imports_without_excel():
    spec = importlib.util.spec_from_file_location("xlwings_demo", "demo/xlwings_demo.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    assert hasattr(module, "WIND_CALL")
    assert hasattr(module, "WIND_TABLE")
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest tests/test_demo_imports.py -v
```

Expected: FAIL because demo files do not exist yet.

- [ ] **Step 3: Implement Streamlit explorer**

Create `demo/streamlit_app.py` with this content:

```python
from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st

from wind_mcp_ui.auth import mask_key, resolve_api_key
from wind_mcp_ui.client import WindMcpClient
from wind_mcp_ui.errors import WindMcpError
from wind_mcp_ui.manifest import available_servers, tools_for_server
from wind_mcp_ui.normalize import result_to_dataframe, result_to_text_or_json

PARAM_TEMPLATES = {
    "price indicators": {"windcode": "600519.SH", "indexes": "中文简称,最新成交价,涨跌幅"},
    "kline": {"windcode": "600519.SH", "begin_date": "20260401", "end_date": "20260430"},
    "quote": {"windcode": "600519.SH"},
    "question": {"question": "贵州茅台2024年ROE和净利润增速", "lang": "中文"},
    "news": {"query": "美联储利率政策", "top_k": 3},
    "economic": {"metricIdsStr": "中国GDP"},
}

st.set_page_config(page_title="Wind MCP Explorer", layout="wide")
st.title("Wind MCP Explorer")

with st.sidebar:
    st.header("Authentication")
    try:
        key_info = resolve_api_key()
        st.success(f"API key found from {key_info.source}: {mask_key(key_info.key)}")
    except WindMcpError as exc:
        st.error(f"{exc.code}: {exc.message}")

server_type = st.selectbox("server_type", available_servers())
tool_name = st.selectbox("tool_name", tools_for_server(server_type))
template_name = st.selectbox("params template", list(PARAM_TEMPLATES.keys()))
params_text = st.text_area("params JSON", value=json.dumps(PARAM_TEMPLATES[template_name], ensure_ascii=False, indent=2), height=180)

if st.button("Run Wind MCP call"):
    try:
        params = json.loads(params_text)
        client = WindMcpClient()
        result = client.call(server_type, tool_name, params)
        parsed = result_to_text_or_json(result)

        tab_table, tab_parsed, tab_raw = st.tabs(["Table", "Parsed", "Raw MCP result"])
        with tab_table:
            try:
                st.dataframe(result_to_dataframe(result), use_container_width=True)
            except Exception as exc:
                st.info(f"Table view is unavailable: {exc}")
        with tab_parsed:
            st.json(parsed if isinstance(parsed, (dict, list)) else {"text": parsed})
        with tab_raw:
            st.json(result)
    except json.JSONDecodeError as exc:
        st.error(f"Invalid params JSON: {exc}")
    except WindMcpError as exc:
        st.error(f"{exc.code}: {exc.message}")
        if exc.details is not None:
            st.json(exc.details)
```

- [ ] **Step 4: Implement xlwings demo**

Create `demo/xlwings_demo.py` with this content:

```python
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import xlwings as xw
except ImportError:
    xw = None

from wind_mcp_ui.client import WindMcpClient
from wind_mcp_ui.errors import WindMcpError
from wind_mcp_ui.helpers import get_kline, get_price_indicators
from wind_mcp_ui.normalize import result_to_table, result_to_text_or_json


def _excel_func(func):
    if xw is None:
        return func
    return xw.func(func)


def _client() -> WindMcpClient:
    return WindMcpClient()


def _error_table(exc: Exception) -> list[list[Any]]:
    if isinstance(exc, WindMcpError):
        return [["ERROR_CODE", "MESSAGE"], [exc.code, exc.message]]
    return [["ERROR_CODE", "MESSAGE"], ["UNKNOWN", str(exc)]]


@_excel_func
def WIND_CALL(server_type: str, tool_name: str, params_json: str) -> str:
    try:
        params = json.loads(params_json)
        result = _client().call(server_type, tool_name, params)
        parsed = result_to_text_or_json(result)
        return parsed if isinstance(parsed, str) else json.dumps(parsed, ensure_ascii=False)
    except Exception as exc:
        return json.dumps(_error_table(exc), ensure_ascii=False)


@_excel_func
def WIND_TABLE(server_type: str, tool_name: str, params_json: str) -> list[list[Any]]:
    try:
        params = json.loads(params_json)
        result = _client().call(server_type, tool_name, params)
        return result_to_table(result)
    except Exception as exc:
        return _error_table(exc)


@_excel_func
def WIND_PRICE(windcode: str, indexes: str) -> list[list[Any]]:
    try:
        result = get_price_indicators(_client(), "stock_data", windcode, indexes)
        return result_to_table(result)
    except Exception as exc:
        return _error_table(exc)


@_excel_func
def WIND_KLINE(windcode: str, begin_date: str, end_date: str) -> list[list[Any]]:
    try:
        result = get_kline(_client(), "stock_data", windcode, begin_date, end_date)
        return result_to_table(result)
    except Exception as exc:
        return _error_table(exc)
```

- [ ] **Step 5: Run demo import tests**

Run:

```bash
pytest tests/test_demo_imports.py -v
```

Expected: all tests PASS.

---

### Task 7: Update project guidance and run full verification

**Files:**
- Modify: `CLAUDE.md`

- [ ] **Step 1: Update `CLAUDE.md` commands section**

Replace the current statement that no root-level commands exist with these commands:

```markdown
## Available commands

Install all development/demo dependencies:

```bash
python -m pip install -e ".[dev,streamlit,excel]"
```

Run the test suite:

```bash
pytest
```

Run a single test file or test:

```bash
pytest tests/test_client.py -v
pytest tests/test_client.py::test_call_sends_initialize_then_tool_call -v
```

Run the Streamlit demo:

```bash
streamlit run demo/streamlit_app.py
```

Use the xlwings demo functions from Excel by pointing xlwings at `demo/xlwings_demo.py`; the module also imports without Excel for smoke tests.
```

Keep the reference Wind MCP CLI examples below this section as reference-only commands.

- [ ] **Step 2: Run full automated tests**

Run:

```bash
pytest -v
```

Expected: all tests PASS. No test should call the real Wind service.

- [ ] **Step 3: Compile Python files**

Run:

```bash
python -m compileall src demo tests
```

Expected: all Python files compile successfully.

- [ ] **Step 4: Import package smoke test**

Run:

```bash
python -c "from wind_mcp_ui import WindMcpClient, load_tool_manifest; print(len(load_tool_manifest()))"
```

Expected: prints `8`.

- [ ] **Step 5: Manual Wind smoke test instructions**

Do not run this automatically in CI or normal verification. If the user wants a real Wind call and has configured `.env`, run:

```bash
python - <<'PY'
from wind_mcp_ui import WindMcpClient
from wind_mcp_ui.normalize import result_to_text_or_json

client = WindMcpClient()
result = client.call("stock_data", "get_stock_price_indicators", {"windcode": "600519.SH", "indexes": "中文简称,最新成交价,涨跌幅"})
print(result_to_text_or_json(result))
PY
```

Expected with a valid key and network access: Wind data output. Expected without a configured key: `KEY_MISSING`.

- [ ] **Step 6: Final checkpoint**

Run:

```bash
git status --short
```

Expected in the current environment: `fatal: not a git repository`. Report changed files explicitly instead of claiming a commit.

---

## Self-review

- Spec coverage: Tasks cover package metadata, safe `.env` support, manifest validation, auth, direct HTTP JSON-RPC client, SSE/plain JSON parsing, structured errors, helpers, normalization, Streamlit demo, xlwings demo, tests, and CLAUDE.md updates.
- Placeholder scan: No placeholder markers are intentionally left in this plan. Code snippets define concrete functions, paths, commands, and expected outcomes.
- Type consistency: `WindMcpClient.call(server_type, tool_name, params)`, `WindMcpError.code`, `load_tool_manifest`, `validate_tool`, `result_to_table`, and helper names are consistent across tasks.
- Scope check: This plan implements one coherent first version and excludes automatic NL routing, business dashboards, committed real keys, and automatic retries.
