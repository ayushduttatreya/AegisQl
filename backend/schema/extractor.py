"""
Schema Extractor — dynamically reads SQLite schema via PRAGMA introspection.
No hardcoded schema. Always reflects the live database.
"""

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ColumnInfo:
    name: str
    dtype: str
    notnull: bool
    primary_key: bool


@dataclass
class ForeignKey:
    from_column: str
    to_table: str
    to_column: str


@dataclass
class TableInfo:
    name: str
    columns: list[ColumnInfo] = field(default_factory=list)
    foreign_keys: list[ForeignKey] = field(default_factory=list)


SchemaMap = dict[str, TableInfo]


def extract_schema(db_path: str | Path) -> SchemaMap:
    """Extract full schema from SQLite database."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    schema: SchemaMap = {}

    # Get all user tables
    tables = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()

    for table_row in tables:
        table_name = table_row["name"]
        table_info = TableInfo(name=table_name)

        # Columns
        columns = cursor.execute(f"PRAGMA table_info('{table_name}')").fetchall()
        for col in columns:
            table_info.columns.append(
                ColumnInfo(
                    name=col["name"],
                    dtype=col["type"],
                    notnull=bool(col["notnull"]),
                    primary_key=bool(col["pk"]),
                )
            )

        # Foreign keys
        fks = cursor.execute(f"PRAGMA foreign_key_list('{table_name}')").fetchall()
        for fk in fks:
            table_info.foreign_keys.append(
                ForeignKey(
                    from_column=fk["from"],
                    to_table=fk["table"],
                    to_column=fk["to"],
                )
            )

        schema[table_name] = table_info

    conn.close()
    return schema


def schema_to_prompt_text(schema: SchemaMap) -> str:
    """Convert schema into a compact text block for LLM prompts."""
    lines: list[str] = ["DATABASE SCHEMA:", ""]
    for table_name, table_info in schema.items():
        col_defs = []
        for col in table_info.columns:
            parts = [f"{col.name} {col.dtype}"]
            if col.primary_key:
                parts.append("PRIMARY KEY")
            if col.notnull:
                parts.append("NOT NULL")
            col_defs.append(", ".join(parts))

        lines.append(f"TABLE {table_name} (")
        for i, col_def in enumerate(col_defs):
            sep = "," if i < len(col_defs) - 1 else ""
            lines.append(f"  {col_def}{sep}")

        # Foreign keys
        for fk in table_info.foreign_keys:
            lines.append(f"  FOREIGN KEY ({fk.from_column}) REFERENCES {fk.to_table}({fk.to_column})")

        lines.append(")")
        lines.append("")

    return "\n".join(lines)


def get_all_table_names(schema: SchemaMap) -> set[str]:
    """Return set of all table names (lowercased)."""
    return {name.lower() for name in schema}


def get_all_column_names(schema: SchemaMap) -> dict[str, set[str]]:
    """Return mapping of table_name (lower) -> set of column names (lower)."""
    return {
        table_name.lower(): {col.name.lower() for col in table_info.columns}
        for table_name, table_info in schema.items()
    }
