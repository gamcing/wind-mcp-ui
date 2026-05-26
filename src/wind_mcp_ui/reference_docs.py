from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

REFERENCE_ROOT = Path(__file__).resolve().parents[2] / "reference" / "wind-skills" / "skills" / "wind-mcp-skill"
REFERENCE_SKILL = REFERENCE_ROOT / "SKILL.md"

SERVER_ROW = re.compile(r"^\| `(?P<name>[^`]+)`\s*\|\s*(?P<description>.+?)\s*\|")
TOOL_ROW = re.compile(r"^\| `(?P<name>get_[^`]+)`\s*\|\s*(?P<description>.+?)\s*\|")
INLINE_TOOL = re.compile(r"^`(?P<name>get_[^`]+)`\s*(?:—\s*)?(?P<description>.+)$")
TOOL_CODE = re.compile(r"`(get_[^`]+)`")


@lru_cache(maxsize=1)
def load_reference_server_descriptions(path: str | Path | None = None) -> dict[str, str]:
    descriptions: dict[str, str] = {}
    for line in _read_reference_lines(path):
        match = SERVER_ROW.match(line)
        if match and not match.group("name").startswith("get_"):
            descriptions[match.group("name")] = _clean_markdown(match.group("description"))
    return descriptions


@lru_cache(maxsize=1)
def load_reference_tool_descriptions(path: str | Path | None = None) -> dict[str, str]:
    lines = _read_reference_lines(path)
    descriptions: dict[str, str] = {}
    descriptions.update(_group_heading_descriptions(lines))

    for line in lines:
        row = TOOL_ROW.match(line)
        if row:
            descriptions[row.group("name")] = _clean_markdown(row.group("description"))
            continue

        inline = INLINE_TOOL.match(line)
        if inline:
            descriptions[inline.group("name")] = _clean_markdown(inline.group("description"))

    return descriptions


DEFAULT_PARAMS: dict[str, dict[str, Any]] = {
    "get_stock_price_indicators": {"windcode": "600519.SH", "indexes": "中文简称,最新成交价,涨跌幅,成交量"},
    "get_stock_kline": {"windcode": "600519.SH", "begin_date": "20260401", "end_date": "20260430"},
    "get_stock_quote": {"windcode": "600519.SH"},
    "get_stock_basicinfo": {"question": "600519.SH公司基本档案", "lang": "中文"},
    "get_stock_fundamentals": {"question": "贵州茅台2024年ROE和净利润增速", "lang": "中文"},
    "get_stock_equity_holders": {"question": "贵州茅台前十大股东", "lang": "中文"},
    "get_stock_events": {"question": "贵州茅台2024年分红事件", "lang": "中文"},
    "get_stock_technicals": {"question": "贵州茅台近60日MACD走势", "lang": "中文"},
    "get_risk_metrics": {"question": "贵州茅台过去1年Beta和波动率", "lang": "中文"},
    "get_global_stock_price_indicators": {"windcode": "AAPL.O", "indexes": "中文简称,最新成交价,涨跌幅,52周最高"},
    "get_global_stock_kline": {"windcode": "00700.HK", "begin_date": "20260401", "end_date": "20260430"},
    "get_global_stock_quote": {"windcode": "AAPL.O"},
    "get_global_stock_basicinfo": {"question": "AAPL.O公司基本档案", "lang": "中文"},
    "get_global_stock_fundamentals": {"question": "腾讯(00700.HK)2024年ROE和营收", "lang": "中文"},
    "get_global_stock_equity_holders": {"question": "腾讯(00700.HK)前十大股东", "lang": "中文"},
    "get_global_stock_events": {"question": "腾讯(00700.HK)分红历史", "lang": "中文"},
    "get_global_stock_technicals": {"question": "AAPL.O的MACD和RSI", "lang": "中文"},
    "get_global_stock_risk_metrics": {"question": "AAPL.O过去1年Beta和波动率", "lang": "中文"},
    "get_fund_price_indicators": {"windcode": "588200.SH", "indexes": "中文简称,最新成交价,IOPV,贴水率"},
    "get_fund_kline": {"windcode": "588200.SH", "begin_date": "20260401", "end_date": "20260430"},
    "get_fund_quote": {"windcode": "588200.SH"},
    "get_fund_info": {"question": "易方达蓝筹精选(005827.OF)基金档案", "lang": "中文"},
    "get_fund_financials": {"question": "005827.OF2024年净利润和分红", "lang": "中文"},
    "get_fund_holdings": {"question": "005827.OF最新一期重仓股", "lang": "中文"},
    "get_fund_performance": {"question": "005827.OF近1年业绩排名", "lang": "中文"},
    "get_fund_holders": {"question": "005827.OF持有人结构", "lang": "中文"},
    "get_fund_company_info": {"question": "易方达基金管理公司档案", "lang": "中文"},
    "get_index_price_indicators": {"windcode": "000300.SH", "indexes": "最新成交价,涨跌幅,成交量,成交额"},
    "get_index_kline": {"windcode": "000300.SH", "begin_date": "20260401", "end_date": "20260430"},
    "get_index_quote": {"windcode": "000300.SH"},
    "get_index_basicinfo": {"question": "沪深300指数档案", "lang": "中文"},
    "get_index_fundamentals": {"question": "沪深300PE/PB历史分位", "lang": "中文"},
    "get_index_technicals": {"question": "中证500的MACD和RSI", "lang": "中文"},
    "get_bond_basicinfo": {"question": "国债2601基本信息", "lang": "中文"},
    "get_bond_issuer_info": {"question": "国债2601发债主体", "lang": "中文"},
    "get_bond_market_data": {"question": "国债2601久期和凸性", "lang": "中文"},
    "get_bond_financial_data": {"question": "国债2601主体2024年营收", "lang": "中文"},
    "get_company_announcements": {"query": "贵州茅台2024年报", "top_k": 5},
    "get_financial_news": {"query": "美联储2026年利率政策最新新闻", "top_k": 5},
    "get_economic_data": {"metricIdsStr": "中国CPI同比", "freq": "月", "beginDate": "20240101", "endDate": "20261231"},
    "get_financial_data": {"question": "查询螺纹钢主力合约最近一周的日收盘价和涨跌幅", "lang": "CNS"},
}


def build_default_params(tool_name: str) -> dict[str, Any]:
    return dict(DEFAULT_PARAMS.get(tool_name, {"question": "贵州茅台2024年ROE和净利润增速", "lang": "中文"}))


def format_option(name: str, descriptions: dict[str, str]) -> str:
    description = descriptions.get(name)
    if not description:
        return name
    return f"{name} — {description}"


def _group_heading_descriptions(lines: list[str]) -> dict[str, str]:
    descriptions: dict[str, str] = {}
    for index, line in enumerate(lines):
        if not line.startswith("#### "):
            continue
        tools = TOOL_CODE.findall(line)
        if not tools:
            continue
        description = _next_description_line(lines, index + 1)
        if description:
            for tool in tools:
                descriptions.setdefault(tool, description)
    return descriptions


def _next_description_line(lines: list[str], start: int) -> str | None:
    for line in lines[start:]:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(("#", "|", ">", "```")):
            continue
        return _clean_markdown(stripped)
    return None


def _read_reference_lines(path: str | Path | None) -> list[str]:
    reference_path = Path(path) if path is not None else REFERENCE_SKILL
    return reference_path.read_text(encoding="utf-8").splitlines()


def _clean_markdown(text: str) -> str:
    text = re.sub(r"<br>`?", " ", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = text.replace("**", "")
    return re.sub(r"\s+", " ", text).strip()
