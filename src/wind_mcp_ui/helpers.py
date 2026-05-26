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
