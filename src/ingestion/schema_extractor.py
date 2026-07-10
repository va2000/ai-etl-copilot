"""Extract table schemas + lightweight profiles from INFORMATION_SCHEMA /
Unity Catalog system tables to feed the Metadata RAG engine."""
from __future__ import annotations

PROFILE_QUERY = """
SELECT table_catalog, table_schema, table_name,
       column_name, data_type, is_nullable
FROM {catalog}.information_schema.columns
WHERE table_schema NOT IN ('information_schema')
ORDER BY table_schema, table_name, ordinal_position
"""


def build_profiles(rows: list) -> dict:
    """Group INFORMATION_SCHEMA rows into per-table column profiles."""
    tables: dict = {}
    for catalog, schema, table, col, dtype, nullable in rows:
        tables.setdefault(f"{catalog}.{schema}.{table}", []).append(
            {"name": col, "dtype": dtype, "nullable": nullable == "YES"}
        )
    return tables
