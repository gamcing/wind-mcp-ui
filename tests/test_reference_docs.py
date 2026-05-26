from wind_mcp_ui.manifest import load_tool_manifest
from wind_mcp_ui.reference_docs import build_default_params, load_reference_server_descriptions, load_reference_tool_descriptions


def test_load_reference_server_descriptions_reads_skill_markdown():
    descriptions = load_reference_server_descriptions()

    assert "A 股" in descriptions["stock_data"]
    assert "财经新闻" in descriptions["financial_docs"]


def test_load_reference_tool_descriptions_pairs_api_function_with_chinese_text():
    descriptions = load_reference_tool_descriptions()

    assert "最新值" in descriptions["get_stock_price_indicators"]
    assert "财经新闻" in descriptions["get_financial_news"]
    assert "自然语言" in descriptions["get_financial_data"]


def test_build_default_params_uses_selected_api_function_signature():
    assert build_default_params("get_stock_price_indicators") == {
        "windcode": "600519.SH",
        "indexes": "中文简称,最新成交价,涨跌幅,成交量",
    }
    assert build_default_params("get_stock_kline") == {
        "windcode": "600519.SH",
        "begin_date": "20260401",
        "end_date": "20260430",
    }
    assert build_default_params("get_stock_quote") == {"windcode": "600519.SH"}
    assert build_default_params("get_financial_news") == {"query": "美联储2026年利率政策最新新闻", "top_k": 5}
    assert build_default_params("get_economic_data") == {
        "metricIdsStr": "中国CPI同比",
        "freq": "月",
        "beginDate": "20240101",
        "endDate": "20261231",
    }
    assert build_default_params("get_financial_data") == {"question": "查询螺纹钢主力合约最近一周的日收盘价和涨跌幅", "lang": "CNS"}


def test_build_default_params_covers_every_manifest_tool_with_skill_examples():
    expected = {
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
    manifest_tools = {tool for tools in load_tool_manifest().values() for tool in tools}

    assert set(expected) == manifest_tools
    for tool_name, params in expected.items():
        assert build_default_params(tool_name) == params


def test_default_text_params_do_not_contain_spaces():
    for tools in load_tool_manifest().values():
        for tool_name in tools:
            params = build_default_params(tool_name)
            for key in ("question", "query", "metricIdsStr"):
                if key in params:
                    assert " " not in params[key]
