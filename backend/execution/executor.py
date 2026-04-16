"""
SQL Execution Engine — read-only SQLite execution with timeout and safety.
"""

import sqlite3
import logging
from dataclasses import dataclass, field
from pathlib import Path

from backend.config import settings

logger = logging.getLogger("aegisql.execution")


@dataclass
class ExecutionResult:
    success: bool = True
    columns: list[str] = field(default_factory=list)
    rows: list[list] = field(default_factory=list)
    row_count: int = 0
    error: str | None = None


def execute_query(sql: str, db_path: str | Path | None = None) -> ExecutionResult:
    """Execute a SELECT query against the SQLite database in read-only mode.

    Safety layers:
    1. Connection opened with ?mode=ro (driver-level read-only)
    2. PRAGMA query_only = ON (secondary safeguard)
    3. Timeout enforcement
    """
    if db_path is None:
        db_path = settings.database_path

    result = ExecutionResult()

    try:
        # Open in read-only mode via URI
        uri = f"file:{db_path}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=settings.query_timeout_seconds)

        # Secondary safeguard
        conn.execute("PRAGMA query_only = ON")

        # Set busy timeout
        conn.execute(f"PRAGMA busy_timeout = {settings.query_timeout_seconds * 1000}")

        cursor = conn.cursor()
        cursor.execute(sql)

        # Extract column names
        if cursor.description:
            result.columns = [desc[0] for desc in cursor.description]

        # Fetch all rows (already limited by validator)
        rows = cursor.fetchall()
        result.rows = [list(row) for row in rows]
        result.row_count = len(result.rows)

        conn.close()
        logger.info("Query executed successfully. %d rows returned.", result.row_count)

    except sqlite3.OperationalError as e:
        error_msg = str(e)
        logger.error("SQLite operational error: %s", error_msg)
        result.success = False
        result.error = f"Database error: {error_msg}"

    except sqlite3.DatabaseError as e:
        error_msg = str(e)
        logger.error("SQLite database error: %s", error_msg)
        result.success = False
        result.error = f"Database error: {error_msg}"

    except Exception as e:
        error_msg = str(e)
        logger.error("Unexpected execution error: %s", error_msg)
        result.success = False
        result.error = f"Execution error: {error_msg}"

    return result
