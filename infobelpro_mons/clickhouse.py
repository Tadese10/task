from __future__ import annotations

from pathlib import Path

import clickhouse_connect
import pandas as pd

from .settings import SETTINGS, Settings


def get_clickhouse_client(settings: Settings = SETTINGS):
    return clickhouse_connect.get_client(
        host=settings.clickhouse_host,
        port=settings.clickhouse_port,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
        database=settings.clickhouse_database,
    )


def execute_sql_file(path: Path, settings: Settings = SETTINGS) -> None:
    sql = path.read_text(encoding="utf-8")
    clickhouse_client = get_clickhouse_client(settings)
    for statement in sql.split(";"):
        statement = statement.strip()
        if statement:
            clickhouse_client.command(statement)


def replace_table_rows(table_name: str, frame: pd.DataFrame, settings: Settings = SETTINGS) -> None:
    clickhouse_client = get_clickhouse_client(settings)
    clickhouse_client.command(f"TRUNCATE TABLE {settings.clickhouse_database}.{table_name}")
    if not frame.empty:
        clickhouse_client.insert_df(f"{settings.clickhouse_database}.{table_name}", frame)


# Backwards-compatible aliases for older local scripts.
client = get_clickhouse_client
replace_table = replace_table_rows
