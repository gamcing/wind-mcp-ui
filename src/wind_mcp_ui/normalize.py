from __future__ import annotations

import json
from typing import Any


def result_to_text_or_json(result: dict[str, Any]) -> Any:
    text = _content_text(result)
    if text is None:
        return result
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def result_to_records(result: dict[str, Any]) -> list[dict[str, Any]]:
    parsed = result_to_text_or_json(result)
    records = _extract_records(parsed)
    if records is not None:
        return records
    return [{"value": parsed}]


def _extract_records(value: Any) -> list[dict[str, Any]] | None:
    if isinstance(value, list):
        if all(isinstance(row, dict) for row in value):
            return value
        return None

    if not isinstance(value, dict):
        return None

    matrix_records = _columns_and_rows_to_records(value)
    if matrix_records is not None:
        return matrix_records

    for key in ("data", "rows", "result", "items"):
        records = _extract_records(value.get(key))
        if records is not None:
            return records

    columnar_records = _columnar_lists_to_records(value)
    if columnar_records is not None:
        return columnar_records

    return [value]


def _columns_and_rows_to_records(value: dict[str, Any]) -> list[dict[str, Any]] | None:
    columns = _column_names(value.get("columns") or value.get("fields"))
    rows = value.get("data") or value.get("rows")
    if columns is None:
        return None
    if not isinstance(rows, list) or not all(isinstance(row, list) for row in rows):
        return None
    return [dict(zip(columns, row, strict=False)) for row in rows]


def _column_names(columns: Any) -> list[str] | None:
    if not isinstance(columns, list):
        return None
    if all(isinstance(column, str) for column in columns):
        return columns
    names = [column.get("name") for column in columns if isinstance(column, dict)]
    if len(names) == len(columns) and all(isinstance(name, str) for name in names):
        return names
    return None


def _columnar_lists_to_records(value: dict[str, Any]) -> list[dict[str, Any]] | None:
    columns = {key: column for key, column in value.items() if isinstance(column, list)}
    if not columns:
        return None
    row_count = len(next(iter(columns.values())))
    if row_count == 0 or any(len(column) != row_count for column in columns.values()):
        return None
    return [{key: column[index] for key, column in columns.items()} for index in range(row_count)]


def result_to_table(result: dict[str, Any]) -> list[list[Any]]:
    records = result_to_records(result)
    if not records:
        return []
    headers = list(dict.fromkeys(key for row in records for key in row.keys()))
    return [headers] + [[row.get(header, "") for header in headers] for row in records]


def result_to_dataframe(result: dict[str, Any]):
    import pandas as pd

    return pd.DataFrame(result_to_records(result))


def _content_text(result: dict[str, Any]) -> str | None:
    content = result.get("content")
    if isinstance(content, list) and content and isinstance(content[0], dict):
        text = content[0].get("text")
        if isinstance(text, str):
            return text
    return None
