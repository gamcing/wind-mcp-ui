__all__ = [
    "WindMcpClient",
    "WindMcpError",
    "get_financial_news",
    "get_kline",
    "get_price_indicators",
    "load_tool_manifest",
    "validate_tool",
]

_EXPORTS = {
    "WindMcpClient": (".client", "WindMcpClient"),
    "WindMcpError": (".errors", "WindMcpError"),
    "get_financial_news": (".helpers", "get_financial_news"),
    "get_kline": (".helpers", "get_kline"),
    "get_price_indicators": (".helpers", "get_price_indicators"),
    "load_tool_manifest": (".manifest", "load_tool_manifest"),
    "validate_tool": (".manifest", "validate_tool"),
}


def __getattr__(name: str):
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, export_name = _EXPORTS[name]
    from importlib import import_module

    value = getattr(import_module(module_name, __name__), export_name)
    globals()[name] = value
    return value
