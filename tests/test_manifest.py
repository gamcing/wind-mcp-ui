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
