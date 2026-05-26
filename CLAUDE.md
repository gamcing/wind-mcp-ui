# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository status

This repository contains `reference/wind-skills`, a local copy of the Wind skills monorepo, plus a Python package under `src/` for requesting Wind MCP data and demos under `demo/` for xlwings and Streamlit workflows.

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

The reference Wind MCP skill can be exercised directly from its skill directory:

```bash
node reference/wind-skills/skills/wind-mcp-skill/scripts/cli.mjs
node reference/wind-skills/skills/wind-mcp-skill/scripts/cli.mjs open-portal
node reference/wind-skills/skills/wind-mcp-skill/scripts/cli.mjs setup-key <KEY> --scope <global|skill>
node reference/wind-skills/skills/wind-mcp-skill/scripts/cli.mjs call <server_type> <tool_name> '<params_json>'
```

Example Wind MCP calls from the reference docs:

```bash
node reference/wind-skills/skills/wind-mcp-skill/scripts/cli.mjs call stock_data get_stock_price_indicators '{"windcode":"600519.SH","indexes":"中文简称,最新成交价,涨跌幅"}'
node reference/wind-skills/skills/wind-mcp-skill/scripts/cli.mjs call fund_data get_fund_kline '{"windcode":"588200.SH","begin_date":"20260401","end_date":"20260430"}'
node reference/wind-skills/skills/wind-mcp-skill/scripts/cli.mjs call financial_docs get_financial_news '{"query":"美联储利率政策","top_k":3}'
```

The reference skill loader/update commands documented upstream are:

```bash
npx skills add Wind-Information-Co-Ltd/wind-skills --skill wind-find-finance-skill -g -y
npx skills add Wind-Information-Co-Ltd/wind-skills --skill wind-mcp-skill -g -y
npx skills update wind-find-finance-skill -g -y
npx skills update wind-mcp-skill -g -y
```

## Wind MCP architecture to preserve

`reference/wind-skills/skills/wind-mcp-skill` is the authoritative reference for Wind data access. Its `scripts/cli.mjs` is a thin JSON-RPC-over-HTTP wrapper around eight Wind MCP server domains. It validates `server_type + tool_name` locally against `references/tool-manifest.json` before making network calls.

The server domains are:

- `stock_data`: A-share stock quotes, K-line/minute data, company profile, financials, holders, events, technicals, risk metrics.
- `global_stock_data`: Hong Kong and US stock quotes and fundamentals.
- `fund_data`: ETF/public fund quotes, K-line, profile, financials, holdings, performance, holders, fund company data.
- `index_data`: index/sector quotes, K-line, profile, fundamentals, technicals.
- `bond_data`: bond profile, issuer info, market data, issuer financial data.
- `financial_docs`: company announcements and financial news RAG.
- `economic_data`: EDB macro and industry indicators.
- `analytics_data`: broad natural-language fallback for Wind data.

When building the Python wrapper, mirror this domain/tool separation instead of collapsing everything into one generic request function. Keep `references/tool-manifest.json` as the source of truth for valid combinations unless the project introduces its own generated manifest.

## Wind MCP calling contract

The reference CLI requires a `WIND_API_KEY`. It resolves the key in this order:

1. Environment variable `WIND_API_KEY`.
2. `config.json` next to `wind-mcp-skill/SKILL.md` with `wind_api_key`.
3. Global `~/.wind-aifinmarket/config` containing `WIND_API_KEY=...`.

For successful `call` commands, stdout is raw MCP `result` content, not an `{ok: true}` envelope. Business data is commonly in `result.content[0].text` and may itself be a JSON string.

For failed commands, stdout is an envelope with only `ok` and `error` top-level fields. Use `error.code` for branching and `error.agent_action` for the prescribed recovery. Important stable codes include `KEY_MISSING`, `INVALID_PARAMS_JSON`, `UNKNOWN_SERVER_TYPE`, `UNKNOWN_TOOL_NAME`, `PARAM_VALIDATION_ERROR`, `NO_RESULTS`, rate-limit errors, key/balance errors, network errors, and server errors.

If implementing the Python library, expose similarly predictable exceptions or result types, and keep the success and failure paths distinct.

## Routing rules from the Wind reference

Follow the reference skill's route ordering when selecting tools:

1. Financial documents/news first: `financial_docs` for announcements, annual reports, prospectuses, news, media reports, or market messages.
2. Macro indicators next: `economic_data` for GDP, CPI, PPI, PMI, social financing, rates, unemployment, imports/exports, and similar metrics.
3. Market time series: select `stock_data`, `global_stock_data`, `fund_data`, or `index_data` based on asset type, then choose price indicators, K-line, or quote tools.
4. Deep domain natural-language tools: fundamentals, holders, events, technicals, risk, fund holdings/performance, issuer financials, etc.
5. Use `analytics_data.get_financial_data` only as fallback when the specialized routes do not cover the request.

Do not let `analytics_data` override a more specific intent.

## Parameter details that matter

- Price indicator calls require `windcode` and `indexes`; `indexes` must use Chinese field names from `reference/wind-skills/skills/wind-mcp-skill/references/indicators.md`.
- K-line tools require both `begin_date` and `end_date` in `yyyyMMdd` format.
- Minute-level quote tools use `begin` and `end`, not `begin_date` and `end_date`.
- Specialized NL tools generally use `{question, lang?}`.
- Financial document tools use `{query, top_k?}`.
- Economic data uses `{metricIdsStr, ...}`.
- The reference skill supports one target per tool call; compare multiple targets by issuing multiple calls.

## Reference skill roles

`reference/wind-skills/skills/wind-find-finance-skill` is a meta-skill. It does not call MCP servers or require an API key. It reads `references/skills-catalog.md` and recommends/install routes for Wind finance skills.

`reference/wind-skills/skills/wind-mcp-skill` is the data access skill and is the main source for API behavior, supported data domains, error semantics, and examples.

## Expected project shape for future implementation

When adding the project code, keep the Python package under `src/` and demos under `demo/`. The user specifically requested two demo surfaces:

- an xlwings demo showing Wind MCP usage from Excel workflows;
- a Streamlit demo showing Wind MCP usage in an interactive web UI.

After those files exist, update this CLAUDE.md with the actual root-level install, run, lint, and test commands discovered from the project configuration.
