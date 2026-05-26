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


def test_client_can_use_explicit_api_key_without_environment(monkeypatch):
    monkeypatch.delenv("WIND_API_KEY", raising=False)
    authorization_headers = []

    def handler(request: httpx.Request) -> httpx.Response:
        authorization_headers.append(request.headers["authorization"])
        return httpx.Response(200, json={"jsonrpc": "2.0", "result": {"content": [{"text": "ok"}]}})

    client = WindMcpClient(api_key="ak_web_form", http_client=httpx.Client(transport=httpx.MockTransport(handler)))

    client.call("stock_data", "get_stock_quote", {"windcode": "600519.SH"})

    assert authorization_headers == ["Bearer ak_web_form", "Bearer ak_web_form"]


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
