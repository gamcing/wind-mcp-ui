from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import streamlit as st
import streamlit.components.v1 as components
from streamlit.runtime.scriptrunner import get_script_run_ctx

from wind_mcp_ui.auth import mask_key
from wind_mcp_ui.client import WindMcpClient
from wind_mcp_ui.errors import WindMcpError
from wind_mcp_ui.kline_view import build_kline_candlestick_spec, build_kline_ohlc_frame, is_kline_tool
from wind_mcp_ui.manifest import available_servers, tools_for_server
from wind_mcp_ui.normalize import result_to_dataframe, result_to_text_or_json
from wind_mcp_ui.reference_docs import (
    build_default_params,
    format_option,
    load_reference_server_descriptions,
    load_reference_tool_descriptions,
)

RUN_COMMAND = "uv run streamlit run demo/streamlit_app.py"
API_PORTAL_URL = "https://aifinmarket.wind.com.cn/#/user/overview"
WIND_API_KEY_COOKIE = "WIND_API_KEY"

APP_CSS = Path(__file__).with_name("streamlit_app.css")


def require_streamlit_runtime() -> None:
    if get_script_run_ctx() is None:
        print(f"请使用 Streamlit 启动本页面：{RUN_COMMAND}")
        raise SystemExit(1)


require_streamlit_runtime()


def load_app_css() -> str:
    return f"<style>{APP_CSS.read_text(encoding='utf-8')}</style>"


def restore_api_key_from_cookie() -> None:
    if "wind_api_key" not in st.session_state:
        cookie_key = st.context.cookies.get(WIND_API_KEY_COOKIE)
        if cookie_key:
            st.session_state["wind_api_key"] = cookie_key


def write_api_key_cookie(api_key: str) -> None:
    components.html(
        f"""
        <script>
        document.cookie = "{WIND_API_KEY_COOKIE}=" + encodeURIComponent({json.dumps(api_key)}) + "; path=/; max-age=2592000; SameSite=Lax";
        window.parent.location.reload();
        </script>
        """,
        height=0,
    )


def clear_api_key_cookie() -> None:
    components.html(
        f"""
        <script>
        document.cookie = "{WIND_API_KEY_COOKIE}=; path=/; max-age=0; SameSite=Lax";
        window.parent.location.reload();
        </script>
        """,
        height=0,
    )


def render_api_key_gate() -> None:
    st.markdown(
        f"""
        <div class="bb-hero">
          <div class="bb-key-card">
            <div class="bb-terminal">WIND MCP TERMINAL</div>
            <h1>连接 Wind 金融数据服务</h1>
            <p class="bb-link">还没有 Key？可从 <a href="{API_PORTAL_URL}" target="_blank">Wind 金融 AI 市场开发者中心</a> 获取。</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center, _ = st.columns([1, 1.4, 1])
    with center:
        with st.form("api_key_form"):
            entered_key = st.text_input("WIND_API_KEY", type="password")
            submitted = st.form_submit_button("进入 Wind MCP Explorer")
        if submitted and entered_key.strip():
            st.session_state["wind_api_key"] = entered_key.strip()
            write_api_key_cookie(entered_key.strip())
            st.info("正在保存 API Key...")
        if submitted and not entered_key.strip():
            st.error("请填写 WIND_API_KEY 后继续。")


def render_bloomberg_dataframe(frame) -> None:
    styled = frame.style.set_table_styles(
        [
            {"selector": "thead th", "props": [("background-color", "#fff"), ("color", "#000"), ("border", "1px solid #000"), ("font-weight", "700")]},
            {"selector": "tbody td", "props": [("background-color", "#fff"), ("color", "#000"), ("border", "1px solid #d7d7d7")]},
            {"selector": "tbody tr:nth-child(even) td", "props": [("background-color", "#f2f2f2")]},
        ]
    ).set_properties(**{"background-color": "#fff", "color": "#000", "border": "1px solid #d7d7d7"})
    st.markdown('<div class="bb-table">', unsafe_allow_html=True)
    st.table(styled)
    st.markdown("</div>", unsafe_allow_html=True)


def start_wind_call() -> None:
    st.session_state["wind_calling"] = True
    st.session_state.pop("wind_call_result", None)
    st.session_state.pop("wind_call_error", None)


def render_call_error(error: dict) -> None:
    st.error(error["message"])
    if error.get("details") is not None:
        st.json(error["details"])


def render_result_tabs(tool_name: str, result: dict) -> None:
    parsed = result_to_text_or_json(result)
    if is_kline_tool(tool_name):
        tab_table, tab_chart, tab_parsed, tab_raw = st.tabs(["K线数据表", "K线可视化", "Parsed", "Raw MCP result"])
        with tab_table:
            render_bloomberg_dataframe(result_to_dataframe(result))
        with tab_chart:
            chart_frame = build_kline_ohlc_frame(result)
            if chart_frame.empty:
                st.info("K线图暂无可视化数据。")
            else:
                st.vega_lite_chart(chart_frame.reset_index(), build_kline_candlestick_spec(), use_container_width=True)
        with tab_parsed:
            st.json(parsed if isinstance(parsed, (dict, list)) else {"text": parsed})
        with tab_raw:
            st.json(result)
        return

    tab_table, tab_parsed, tab_raw = st.tabs(["Table", "Parsed", "Raw MCP result"])
    with tab_table:
        render_bloomberg_dataframe(result_to_dataframe(result))
    with tab_parsed:
        st.json(parsed if isinstance(parsed, (dict, list)) else {"text": parsed})
    with tab_raw:
        st.json(result)


st.set_page_config(page_title="Wind MCP Explorer", layout="wide")
st.markdown(load_app_css(), unsafe_allow_html=True)
restore_api_key_from_cookie()

if "wind_api_key" not in st.session_state:
    render_api_key_gate()
    st.stop()

api_key = st.session_state["wind_api_key"]
server_descriptions = load_reference_server_descriptions()
tool_descriptions = load_reference_tool_descriptions()

top_left, top_right = st.columns([3, 1])
with top_left:
    st.markdown('<div class="bb-terminal">Bloomberg-style Wind MCP Explorer</div>', unsafe_allow_html=True)
    st.title("Wind MCP Explorer")
    st.caption("选择 server_type 和 api_function。下拉说明来自 reference/wind-skills/skills/wind-mcp-skill/SKILL.md。")
with top_right:
    st.caption(f"API key ready: {mask_key(api_key)}")
    if st.button("清除 API Key"):
        del st.session_state["wind_api_key"]
        clear_api_key_cookie()
        st.info("正在清除 API Key...")

server_type = st.selectbox(
    "1. 选择 server_type",
    available_servers(),
    format_func=lambda value: format_option(value, server_descriptions),
)
tool_name = st.selectbox(
    "2. 选择 api_function",
    tools_for_server(server_type),
    format_func=lambda value: format_option(value, tool_descriptions),
)
params_text = st.text_area("3. 填写 params JSON", value=json.dumps(build_default_params(tool_name), ensure_ascii=False, indent=2), height=180)

call_button_label = "CALLING" if st.session_state.get("wind_calling", False) else "Run Wind MCP call"
st.button(
    call_button_label,
    disabled=st.session_state.get("wind_calling", False),
    on_click=start_wind_call,
)

if st.session_state.get("wind_calling", False):
    st.info("CALLING")
    try:
        params = json.loads(params_text)
        result = WindMcpClient(api_key=api_key).call(server_type, tool_name, params)
        st.session_state["wind_call_result"] = {"tool_name": tool_name, "result": result}
    except json.JSONDecodeError as exc:
        st.session_state["wind_call_error"] = {"message": f"Invalid params JSON: {exc}"}
    except WindMcpError as exc:
        st.session_state["wind_call_error"] = {"message": f"{exc.code}: {exc.message}", "details": exc.details}
    finally:
        st.session_state["wind_calling"] = False
        st.rerun()

if "wind_call_result" in st.session_state:
    saved = st.session_state["wind_call_result"]
    render_result_tabs(saved["tool_name"], saved["result"])
elif "wind_call_error" in st.session_state:
    render_call_error(st.session_state["wind_call_error"])
