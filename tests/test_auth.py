from pathlib import Path

import pytest

from wind_mcp_ui.auth import ApiKeyInfo, mask_key, resolve_api_key
from wind_mcp_ui.errors import WindMcpError


def test_mask_key_hides_middle_characters():
    assert mask_key("ak_1234567890") == "ak_1***7890"
    assert mask_key("abcd1234") == "***"
    assert mask_key("short") == "***"


def test_api_key_info_repr_does_not_expose_key():
    info = ApiKeyInfo(key="ak_secret_value", source="environment")

    assert "ak_secret_value" not in repr(info)


def test_resolve_api_key_prefers_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("WIND_API_KEY", "ak_from_env")
    project_env = tmp_path / ".env"
    project_env.write_text("WIND_API_KEY=ak_from_project\n", encoding="utf-8")

    info = resolve_api_key(project_root=tmp_path, global_config=tmp_path / "missing")

    assert info == ApiKeyInfo(key="ak_from_env", source="environment", path=None)


def test_resolve_api_key_reads_project_env(monkeypatch, tmp_path):
    monkeypatch.delenv("WIND_API_KEY", raising=False)
    project_env = tmp_path / ".env"
    project_env.write_text("WIND_API_KEY=ak_from_project\n", encoding="utf-8")

    info = resolve_api_key(project_root=tmp_path, global_config=tmp_path / "missing")

    assert info.key == "ak_from_project"
    assert info.source == "project_env"
    assert info.path == project_env


def test_resolve_api_key_reads_current_directory_env_by_default(monkeypatch, tmp_path):
    monkeypatch.delenv("WIND_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    project_env = tmp_path / ".env"
    project_env.write_text("WIND_API_KEY=ak_from_cwd\n", encoding="utf-8")

    info = resolve_api_key(global_config=tmp_path / "missing")

    assert info.key == "ak_from_cwd"
    assert info.source == "project_env"
    assert info.path == project_env


def test_resolve_api_key_reads_global_config(monkeypatch, tmp_path):
    monkeypatch.delenv("WIND_API_KEY", raising=False)
    global_config = tmp_path / "config"
    global_config.write_text("export WIND_API_KEY=ak_from_global\n", encoding="utf-8")

    info = resolve_api_key(project_root=tmp_path, global_config=global_config)

    assert info.key == "ak_from_global"
    assert info.source == "global_config"
    assert info.path == global_config


def test_resolve_api_key_raises_when_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("WIND_API_KEY", raising=False)

    with pytest.raises(WindMcpError) as exc_info:
        resolve_api_key(project_root=tmp_path, global_config=tmp_path / "missing")

    assert exc_info.value.code == "KEY_MISSING"
