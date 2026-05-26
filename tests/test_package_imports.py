def test_errors_submodule_import_does_not_require_future_modules():
    from wind_mcp_ui.errors import WindMcpError

    assert str(WindMcpError("X", "ok")) == "X: ok"
