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


def test_result_to_records_converts_columns_and_data_rows():
    result = {"content": [{"text": "{\"columns\":[\"日期\",\"收盘价\"],\"data\":[[\"20260401\",10.5],[\"20260402\",11.2]]}"}]}

    assert result_to_records(result) == [
        {"日期": "20260401", "收盘价": 10.5},
        {"日期": "20260402", "收盘价": 11.2},
    ]


def test_result_to_records_finds_nested_records_in_mcp_payload():
    result = {"content": [{"text": "{\"result\":{\"data\":[{\"证券代码\":\"600519.SH\",\"最新成交价\":1700.0}]}}"}]}

    assert result_to_records(result) == [{"证券代码": "600519.SH", "最新成交价": 1700.0}]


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
