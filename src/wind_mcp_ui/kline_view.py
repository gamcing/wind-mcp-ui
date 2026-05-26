from __future__ import annotations

from typing import Any

from .normalize import result_to_records

KLINE_TOOLS = {
    "get_stock_kline",
    "get_fund_kline",
    "get_global_stock_kline",
    "get_index_kline",
}

DATE_COLUMNS = ("日期", "交易日期", "trade_date", "date", "datetime", "time", "TIME")
OPEN_COLUMNS = ("开盘价", "open", "开盘", "OPEN")
HIGH_COLUMNS = ("最高价", "high", "最高", "HIGH")
LOW_COLUMNS = ("最低价", "low", "最低", "LOW")
PRICE_COLUMNS = ("收盘价", "close", "收盘", "最新成交价", "MATCH")


def is_kline_tool(tool_name: str) -> bool:
    return tool_name in KLINE_TOOLS


def build_kline_chart_frame(result: dict[str, Any]):
    import pandas as pd

    frame = pd.DataFrame(result_to_records(result))
    if frame.empty:
        return frame

    date_column = _first_existing_column(frame, DATE_COLUMNS)
    price_column = _first_existing_column(frame, PRICE_COLUMNS)
    if date_column is None or price_column is None:
        return frame

    chart_frame = frame[[date_column, price_column]].copy()
    chart_frame[price_column] = pd.to_numeric(chart_frame[price_column], errors="coerce")
    chart_frame = chart_frame.dropna(subset=[price_column])
    return chart_frame.set_index(date_column)


def build_kline_ohlc_frame(result: dict[str, Any]):
    import pandas as pd

    frame = pd.DataFrame(result_to_records(result))
    if frame.empty:
        return frame

    columns = {
        "date": _first_existing_column(frame, DATE_COLUMNS),
        "open": _first_existing_column(frame, OPEN_COLUMNS),
        "high": _first_existing_column(frame, HIGH_COLUMNS),
        "low": _first_existing_column(frame, LOW_COLUMNS),
        "close": _first_existing_column(frame, PRICE_COLUMNS),
    }
    if any(column is None for column in columns.values()):
        return pd.DataFrame()

    ohlc_frame = frame[[columns["date"], columns["open"], columns["high"], columns["low"], columns["close"]]].copy()
    ohlc_frame.columns = ["date", "open", "high", "low", "close"]
    for column in ("open", "high", "low", "close"):
        ohlc_frame[column] = pd.to_numeric(ohlc_frame[column], errors="coerce")
    ohlc_frame = ohlc_frame.dropna(subset=["open", "high", "low", "close"])
    ohlc_frame["date"] = pd.to_datetime(ohlc_frame["date"], errors="coerce")
    ohlc_frame = ohlc_frame.dropna(subset=["date"])
    return ohlc_frame.set_index("date")


def build_kline_candlestick_spec() -> dict[str, Any]:
    color_condition = {
        "condition": {"test": "datum.close >= datum.open", "value": "#0f9d58"},
        "value": "#d93025",
    }
    return {
        "mark": {"tooltip": True},
        "encoding": {"x": {"field": "date", "type": "temporal", "axis": {"format": "%m-%d", "labelAngle": -45, "title": "日期"}}},
        "layer": [
            {
                "mark": "rule",
                "encoding": {
                    "y": {"field": "low", "type": "quantitative", "title": "价格", "scale": {"zero": False, "nice": True}},
                    "y2": {"field": "high"},
                    "color": color_condition,
                },
            },
            {
                "mark": {"type": "bar", "size": 8},
                "encoding": {
                    "y": {"field": "open", "type": "quantitative", "scale": {"zero": False, "nice": True}},
                    "y2": {"field": "close"},
                    "color": color_condition,
                },
            },
        ],
    }


def _first_existing_column(frame, candidates: tuple[str, ...]) -> str | None:
    for candidate in candidates:
        if candidate in frame.columns:
            return candidate
    return None
