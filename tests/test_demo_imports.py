import importlib.util
from pathlib import Path


def test_streamlit_demo_file_exists():
    assert Path("demo/streamlit_app.py").exists()


def test_xlwings_demo_file_exists():
    assert Path("demo/xlwings_demo.py").exists()


def test_xlwings_demo_imports_without_excel():
    spec = importlib.util.spec_from_file_location("xlwings_demo", "demo/xlwings_demo.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    assert hasattr(module, "WIND_CALL")
    assert hasattr(module, "WIND_TABLE")


def test_streamlit_demo_guides_api_key_and_uses_bloomberg_theme():
    source = Path("demo/streamlit_app.py").read_text(encoding="utf-8")
    css = Path("demo/streamlit_app.css").read_text(encoding="utf-8")
    styled_source = source + css

    assert "https://aifinmarket.wind.com.cn/#/user/overview" in source
    assert "uv run streamlit run demo/streamlit_app.py" in source
    assert "get_script_run_ctx" in source
    assert "streamlit_app.css" in source
    assert "bb-key-card" in styled_source
    assert "BWHaasGroteskWeb" in styled_source
    assert "#f2f2f2" in styled_source
    assert "K线可视化" in source
    assert "st.vega_lite_chart" in source
    assert "st.plotly_chart" not in source
    assert "st.line_chart" not in source
    assert "[data-testid=\"stHeader\"]" in styled_source
    assert "display: none" in styled_source
    assert "render_bloomberg_dataframe" in source
    assert ".bb-table .dataframe th { background-color: #fff !important; color: #000 !important;" in styled_source
    assert ".bb-table .dataframe th *" in styled_source
    assert ".stButton > button *" in styled_source
    assert ".stFormSubmitButton > button *" in styled_source
    assert "CALLING" in source
    assert "disabled=st.session_state.get(\"wind_calling\", False)" in source
    assert "on_click=start_wind_call" in source
    assert "WIND_API_KEY_COOKIE" in source
    assert "st.context.cookies.get(WIND_API_KEY_COOKIE)" in source
    assert "document.cookie" in source
    assert "max-age=2592000" in source
    assert source.count("window.parent.location.reload()") == 2
    assert "max-age=0" in source
    assert "st.rerun()" not in source[source.index("def render_api_key_gate"):source.index("def render_bloomberg_dataframe")]
    assert "st.rerun()" not in source[source.index("if st.button(\"清除 API Key\")"):source.index("server_type = st.selectbox")]
    assert "with st.sidebar" not in source
