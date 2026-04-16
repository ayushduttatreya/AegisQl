"""
SQL Validation Engine — multi-layer validation pipeline.
Checks safety, schema alignment, join correctness, and enforces LIMIT.
"""

import re
import logging
from dataclasses import dataclass, field

import sqlparse
from sqlparse.sql import IdentifierList, Identifier, Where, Parenthesis
from sqlparse.tokens import Keyword, DML

from backend.schema.extractor import SchemaMap, get_all_table_names, get_all_column_names

logger = logging.getLogger("aegisql.validation")

# Unsafe keywords — any of these in the statement type = rejected
UNSAFE_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|REVOKE|MERGE)\b",
    re.IGNORECASE,
)


@dataclass
class ValidationResult:
    valid: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    modified_sql: str | None = None  # Set if SQL was rewritten (e.g., LIMIT added)

    def add_error(self, msg: str) -> None:
        self.valid = False
        self.errors.append(msg)

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)


def validate_sql(sql: str, schema: SchemaMap, max_rows: int = 100) -> ValidationResult:
    """Run the full validation pipeline on a SQL string.

    Returns a ValidationResult with errors, warnings, and optionally modified SQL.
    """
    result = ValidationResult()
    sql = sql.strip()

    if not sql:
        result.add_error("Empty SQL query")
        return result

    # Strip markdown code fences if present (LLM sometimes wraps SQL)
    sql = _strip_code_fences(sql)

    # 1. Unsafe keyword scan
    _check_unsafe_keywords(sql, result)
    if not result.valid:
        return result

    # 2. Parse with sqlparse
    parsed_statements = sqlparse.parse(sql)
    if len(parsed_statements) == 0:
        result.add_error("Could not parse SQL")
        return result

    if len(parsed_statements) > 1:
        result.add_error("Multiple SQL statements detected. Only single SELECT queries are allowed.")
        return result

    stmt = parsed_statements[0]

    # 3. Statement type check
    stmt_type = stmt.get_type()
    if stmt_type != "SELECT":
        result.add_error(f"Only SELECT queries are allowed. Got: {stmt_type or 'UNKNOWN'}")
        return result

    # 4. Schema alignment — check tables and columns
    _check_schema_alignment(sql, schema, result)

    # 5. Join validation — detect Cartesian products
    _check_joins(sql, schema, result)

    # 6. LIMIT enforcement
    sql = _enforce_limit(sql, max_rows, result)

    result.modified_sql = sql
    return result


def _strip_code_fences(sql: str) -> str:
    """Remove markdown code fences that LLMs sometimes add."""
    sql = sql.strip()
    if sql.startswith("```"):
        lines = sql.split("\n")
        # Remove first line (```sql or ```)
        lines = lines[1:]
        # Remove last line if it's ```
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        sql = "\n".join(lines).strip()
    return sql


def _check_unsafe_keywords(sql: str, result: ValidationResult) -> None:
    """Check for dangerous SQL keywords."""
    # Remove string literals and comments to avoid false positives
    cleaned = _remove_strings_and_comments(sql)
    match = UNSAFE_KEYWORDS.search(cleaned)
    if match:
        keyword = match.group(0).upper()
        result.add_error(
            f"BLOCKED: Unsafe SQL operation '{keyword}' detected. Only SELECT queries are allowed."
        )


def _remove_strings_and_comments(sql: str) -> str:
    """Remove string literals and comments to prevent false positives in keyword detection."""
    # Remove single-line comments
    sql = re.sub(r"--[^\n]*", "", sql)
    # Remove multi-line comments
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    # Remove single-quoted strings
    sql = re.sub(r"'[^']*'", "''", sql)
    # Remove double-quoted identifiers
    sql = re.sub(r'"[^"]*"', '""', sql)
    return sql


def _check_schema_alignment(sql: str, schema: SchemaMap, result: ValidationResult) -> None:
    """Verify that all referenced tables and columns exist in the schema."""
    valid_tables = get_all_table_names(schema)
    valid_columns = get_all_column_names(schema)

    # All valid column names across all tables
    all_columns = set()
    for cols in valid_columns.values():
        all_columns.update(cols)

    # Extract table references from SQL
    referenced_tables = _extract_table_references(sql)

    for table in referenced_tables:
        if table.lower() not in valid_tables:
            result.add_error(
                f"Table '{table}' does not exist in schema. "
                f"Valid tables: {', '.join(sorted(valid_tables))}"
            )

    # Extract column references
    referenced_columns = _extract_column_references(sql)

    for col in referenced_columns:
        # Handle table.column notation
        if "." in col:
            parts = col.split(".", 1)
            table_ref = parts[0].lower()
            col_name = parts[1].lower()
            if table_ref in valid_columns and col_name not in valid_columns[table_ref]:
                # Check if it's an alias — skip if table not in schema
                if table_ref in valid_tables:
                    result.add_error(
                        f"Column '{col_name}' does not exist in table '{table_ref}'. "
                        f"Valid columns: {', '.join(sorted(valid_columns.get(table_ref, set())))}"
                    )
        else:
            col_lower = col.lower()
            # Skip SQL keywords, functions, and aliases
            if col_lower in _SQL_NOISE:
                continue
            # Skip numeric literals and wildcards
            if col_lower == "*" or col_lower.isdigit():
                continue
            # Check if column exists in any table
            if col_lower not in all_columns:
                # Not necessarily an error — could be an alias or function
                # Only warn, don't block
                pass


def _extract_table_references(sql: str) -> list[str]:
    """Extract table names from FROM and JOIN clauses."""
    tables: list[str] = []

    # Match FROM clause tables
    from_pattern = re.compile(
        r"\bFROM\s+(\w+)", re.IGNORECASE
    )
    tables.extend(m.group(1) for m in from_pattern.finditer(sql))

    # Match JOIN clause tables
    join_pattern = re.compile(
        r"\bJOIN\s+(\w+)", re.IGNORECASE
    )
    tables.extend(m.group(1) for m in join_pattern.finditer(sql))

    return tables


def _extract_column_references(sql: str) -> list[str]:
    """Extract column-like identifiers from SQL (best-effort)."""
    # Remove string literals first
    cleaned = re.sub(r"'[^']*'", "", sql)
    # Find word.word or standalone words that look like columns
    refs = re.findall(r"(\w+\.\w+|\b[a-zA-Z_]\w*)", cleaned)
    return refs


def _check_joins(sql: str, schema: SchemaMap, result: ValidationResult) -> None:
    """Detect potential Cartesian products in multi-table queries."""
    tables = _extract_table_references(sql)
    unique_tables = set(t.lower() for t in tables)

    if len(unique_tables) <= 1:
        return

    # Check for explicit JOIN or WHERE join condition
    sql_upper = sql.upper()
    has_explicit_join = "JOIN" in sql_upper
    has_where = "WHERE" in sql_upper

    if not has_explicit_join and not has_where:
        result.add_warning(
            f"Multiple tables referenced ({', '.join(unique_tables)}) without explicit JOIN or WHERE conditions. "
            "This may produce a Cartesian product."
        )

    # Check for comma-separated tables in FROM (implicit join)
    from_match = re.search(r"\bFROM\s+([\w\s,]+?)(?:\bWHERE\b|\bJOIN\b|\bGROUP\b|\bORDER\b|\bLIMIT\b|$)", sql, re.IGNORECASE)
    if from_match:
        from_clause = from_match.group(1)
        if "," in from_clause:
            result.add_warning(
                "Comma-separated table list detected in FROM clause. "
                "Use explicit JOIN for clarity and safety."
            )


def _enforce_limit(sql: str, max_rows: int, result: ValidationResult) -> str:
    """Add LIMIT clause if missing."""
    # Check if LIMIT already exists
    if re.search(r"\bLIMIT\s+\d+", sql, re.IGNORECASE):
        # Check if existing limit exceeds max
        limit_match = re.search(r"\bLIMIT\s+(\d+)", sql, re.IGNORECASE)
        if limit_match:
            existing_limit = int(limit_match.group(1))
            if existing_limit > max_rows:
                result.add_warning(
                    f"LIMIT {existing_limit} exceeds maximum allowed ({max_rows}). Reduced to {max_rows}."
                )
                sql = re.sub(
                    r"\bLIMIT\s+\d+",
                    f"LIMIT {max_rows}",
                    sql,
                    flags=re.IGNORECASE,
                )
        return sql

    # No LIMIT — add one
    result.add_warning(f"No LIMIT clause found. Added LIMIT {max_rows} for safety.")

    # Handle trailing semicolons
    sql = sql.rstrip().rstrip(";").rstrip()
    sql = f"{sql}\nLIMIT {max_rows}"
    return sql


# Common SQL keywords/functions to ignore during column validation
_SQL_NOISE = {
    "select", "from", "where", "and", "or", "not", "in", "is", "null",
    "as", "on", "join", "inner", "left", "right", "outer", "full",
    "group", "by", "order", "asc", "desc", "having", "limit", "offset",
    "count", "sum", "avg", "min", "max", "distinct", "between", "like",
    "case", "when", "then", "else", "end", "cast", "coalesce", "ifnull",
    "upper", "lower", "length", "trim", "substr", "replace", "round",
    "date", "datetime", "strftime", "julianday", "total", "abs",
    "exists", "union", "all", "any", "cross", "natural", "using",
    "with", "recursive", "over", "partition", "row_number", "rank",
    "dense_rank", "rows", "range", "unbounded", "preceding", "following",
    "current", "row", "true", "false",
}
