# Wind MCP Python Client and Demo Design

## Goal

Build a Python package under `src/` that requests Wind MCP data directly through the same HTTP JSON-RPC contract used by `reference/wind-skills/skills/wind-mcp-skill`. Add two demos under `demo/`: a Streamlit generic explorer and an xlwings-friendly Excel surface.

The implementation must not hardcode or commit the user's real Wind API key. The project may support a root `.env` file, but only `.env.example` and `.gitignore` should be committed.

## Chosen approach

Use a clear layered client, not a Node CLI wrapper and not a business-specific dashboard.

The package exposes both:

- a raw API: `WindMcpClient.call(server_type, tool_name, params)`;
- convenience helpers for common examples such as price indicators, K-line data, and financial news.

This keeps the full Wind MCP surface available while making the demos easy to use.

## Project structure

```text
pyproject.toml
.env.example
.gitignore
src/
  wind_mcp_ui/
    __init__.py
    auth.py
    manifest.py
    errors.py
    client.py
    helpers.py
    normalize.py
demo/
  streamlit_app.py
  xlwings_demo.py
tests/
```

## Components

### `auth.py`

Resolve the API key without exposing it. Lookup order:

1. `WIND_API_KEY` environment variable.
2. Project root `.env` with `WIND_API_KEY=...`.
3. Global `~/.wind-aifinmarket/config` with `WIND_API_KEY=...`.

Return key metadata such as source type for UI status, but never return or display the raw key outside the client internals.

### `manifest.py`

Load `reference/wind-skills/skills/wind-mcp-skill/references/tool-manifest.json` and validate legal `server_type + tool_name` combinations before any network call.

The manifest remains the source of truth for valid tools. Demos should use it to populate server and tool selectors.

### `errors.py`

Define `WindMcpError` with fields:

- `code`
- `message`
- `server_type`
- `tool_name`
- optional raw details

Use stable codes aligned with the Wind reference, including `KEY_MISSING`, `UNKNOWN_SERVER_TYPE`, `UNKNOWN_TOOL_NAME`, `PARAM_VALIDATION_ERROR`, `NETWORK_ERROR`, `MCP_PROTOCOL_ERROR`, `NO_RESULTS`, and rate-limit/key/balance/server codes.

### `client.py`

Implement direct Wind MCP HTTP calls:

1. Validate `server_type` and `tool_name`.
2. Resolve API key.
3. Send MCP `initialize` to the selected endpoint.
4. Send `tools/call` with `{name, arguments, _meta}`.
5. Parse plain JSON or SSE responses.
6. Return the raw MCP `result` on success.
7. Raise `WindMcpError` on local, network, HTTP, JSON-RPC, or embedded business errors.

The server endpoint registry mirrors the eight Wind domains: `stock_data`, `global_stock_data`, `fund_data`, `index_data`, `bond_data`, `financial_docs`, `economic_data`, and `analytics_data`.

### `helpers.py`

Provide small wrappers over the raw client:

- `get_price_indicators(client, server_type, windcode, indexes)`
- `get_kline(client, server_type, windcode, begin_date, end_date, **options)`
- `get_financial_news(client, query, top_k=3)`

These helpers should not implement automatic intent routing. They only reduce boilerplate for common demos.

### `normalize.py`

Convert MCP results into display-friendly shapes:

- extract `content[0].text` when present;
- parse JSON strings when possible;
- preserve plain text when JSON parsing fails;
- convert list/dict records into `pandas.DataFrame` when pandas is installed;
- provide a fallback 2D table for xlwings.

## Streamlit demo

`demo/streamlit_app.py` is a generic explorer.

UI:

- sidebar: API key status and source type, never the raw key;
- `server_type` selectbox;
- `tool_name` selectbox filtered by manifest;
- params input with common templates and raw JSON textarea;
- run button;
- output tabs for table, parsed JSON, raw MCP result, and errors.

The demo should constrain invalid tool choices through the manifest but still allow arbitrary valid params through raw JSON.

## xlwings demo

`demo/xlwings_demo.py` exposes Excel-friendly functions:

- `WIND_CALL(server_type, tool_name, params_json)` returns compact JSON or text;
- `WIND_TABLE(server_type, tool_name, params_json)` returns a 2D array;
- `WIND_PRICE(windcode, indexes)` calls `stock_data.get_stock_price_indicators`;
- `WIND_KLINE(windcode, begin_date, end_date)` calls `stock_data.get_stock_kline`.

Excel-facing errors return a small table containing `ERROR_CODE` and `MESSAGE` instead of surfacing Python tracebacks.

## Dependency model

Use `pyproject.toml` with optional extras:

- core dependency: `httpx`;
- `.env` support: `python-dotenv`;
- data display: `pandas`;
- `streamlit` extra: Streamlit app dependencies;
- `excel` extra: xlwings dependencies;
- `dev` extra: pytest and test helpers.

## Testing strategy

Automated tests should avoid real Wind calls.

Cover:

- manifest loading and invalid server/tool validation;
- API key source precedence using temporary environment/config files;
- plain JSON and SSE parsing;
- HTTP/status/error-code mapping;
- embedded MCP/business error detection;
- result normalization to parsed objects and tables.

Real Wind calls are manual smoke tests only, because they require a valid key, network access, permissions, and quota.

## Non-goals for first version

- No automatic natural-language routing.
- No business analysis workflow.
- No Streamlit market dashboard.
- No committed real API key.
- No automatic retry loop.

## Success criteria

- A Python caller can use `WindMcpClient.call(...)` for any valid manifest tool.
- Streamlit can run as a generic explorer over all server/tool combinations.
- xlwings functions can return scalar JSON/text and 2D table output.
- Missing keys and invalid tool combinations fail with clear structured errors.
- Tests validate local behavior without hitting Wind servers.
