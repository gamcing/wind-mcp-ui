from wind_mcp_ui.kline_view import build_kline_candlestick_spec, build_kline_chart_frame, build_kline_ohlc_frame, is_kline_tool


def test_is_kline_tool_matches_supported_kline_api_functions():
    assert is_kline_tool("get_stock_kline")
    assert is_kline_tool("get_fund_kline")
    assert is_kline_tool("get_global_stock_kline")
    assert is_kline_tool("get_index_kline")
    assert not is_kline_tool("get_stock_quote")


def test_build_kline_chart_frame_uses_date_and_close_columns():
    result = {
        "content": [
            {
                "text": '{"data":[{"日期":"20260401","收盘价":10.5,"开盘价":10.1},{"日期":"20260402","收盘价":11.2,"开盘价":10.6}]}'
            }
        ]
    }

    frame = build_kline_chart_frame(result)

    assert list(frame.index.astype(str)) == ["20260401", "20260402"]
    assert frame["收盘价"].tolist() == [10.5, 11.2]


def test_build_kline_chart_frame_falls_back_to_english_columns():
    result = {"content": [{"text": '{"data":[{"trade_date":"2026-04-01","close":10.5},{"trade_date":"2026-04-02","close":11.2}]}'}]}

    frame = build_kline_chart_frame(result)

    assert list(frame.index.astype(str)) == ["2026-04-01", "2026-04-02"]
    assert frame["close"].tolist() == [10.5, 11.2]


def test_build_kline_chart_frame_expands_columnar_list_payloads():
    result = {"content": [{"text": '{"time":["20260401","20260402"],"close":[10.5,11.2],"open":[10.1,10.6]}'}]}

    frame = build_kline_chart_frame(result)

    assert list(frame.index.astype(str)) == ["20260401", "20260402"]
    assert frame["close"].tolist() == [10.5, 11.2]


def test_build_kline_chart_frame_handles_wind_matrix_columns():
    result = {
        "content": [
            {
                "text": '{"data":{"columns":[{"name":"TIME","type":"string"},{"name":"MATCH","type":"string"}],"rows":[["2026-04-01T00:00:00.000+08:00","1459.44"],["2026-04-02T00:00:00.000+08:00","1462.12"]]}}'
            }
        ]
    }

    frame = build_kline_chart_frame(result)

    assert list(frame.index.astype(str)) == ["2026-04-01T00:00:00.000+08:00", "2026-04-02T00:00:00.000+08:00"]
    assert frame["MATCH"].tolist() == [1459.44, 1462.12]


def test_build_kline_ohlc_frame_handles_wind_matrix_columns():
    result = {
        "content": [
            {
                "text": '{"data":{"columns":[{"name":"TIME","type":"string"},{"name":"OPEN","type":"string"},{"name":"MATCH","type":"string"},{"name":"HIGH","type":"string"},{"name":"LOW","type":"string"}],"rows":[["2026-04-01T00:00:00.000+08:00","1464.49","1459.44","1469.99","1452.88"],["2026-04-02T00:00:00.000+08:00","1459.44","1462.12","1470.00","1450.10"]]}}'
            }
        ]
    }

    frame = build_kline_ohlc_frame(result)

    assert list(frame.index.strftime("%m-%d")) == ["04-01", "04-02"]
    assert frame.to_dict("list") == {
        "open": [1464.49, 1459.44],
        "high": [1469.99, 1470.0],
        "low": [1452.88, 1450.1],
        "close": [1459.44, 1462.12],
    }


def test_build_kline_candlestick_spec_uses_vega_lite_layers():
    spec = build_kline_candlestick_spec()

    assert spec["layer"][0]["mark"] == "rule"
    assert spec["layer"][1]["mark"]["type"] == "bar"
    assert spec["layer"][0]["encoding"]["y"]["field"] == "low"
    assert spec["layer"][0]["encoding"]["y"]["scale"] == {"zero": False, "nice": True}
    assert spec["layer"][0]["encoding"]["y2"]["field"] == "high"
    assert spec["layer"][1]["encoding"]["y"]["field"] == "open"
    assert spec["layer"][1]["encoding"]["y"]["scale"] == {"zero": False, "nice": True}
    assert spec["layer"][1]["encoding"]["y2"]["field"] == "close"
    assert spec["encoding"]["x"]["type"] == "temporal"
    assert spec["encoding"]["x"]["axis"]["format"] == "%m-%d"
