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
