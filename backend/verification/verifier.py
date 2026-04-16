"""
Result Verification Engine — sanity checks on query results.
Detects empty results, null-heavy columns, negative values, and extreme outliers.
"""

import logging
from dataclasses import dataclass, field

logger = logging.getLogger("aegisql.verification")

# Column name patterns that should never have negative values
NON_NEGATIVE_COLUMNS = {"total_amount", "price", "quantity", "total", "amount", "count", "sum"}


@dataclass
class VerificationResult:
    consistent: bool = True
    issues: list[str] = field(default_factory=list)

    def add_issue(self, msg: str) -> None:
        self.consistent = False
        self.issues.append(msg)


def verify_results(
    columns: list[str],
    rows: list[list],
    row_count: int,
    max_rows: int = 100,
) -> VerificationResult:
    """Run sanity checks on query results.

    Returns VerificationResult indicating if results are consistent.
    """
    result = VerificationResult()

    # 1. Empty result check
    if row_count == 0:
        result.add_issue("Query returned 0 rows. The result set is empty.")
        return result

    # 2. Null density check
    _check_null_density(columns, rows, result)

    # 3. Negative value check for columns that shouldn't be negative
    _check_negative_values(columns, rows, result)

    # 4. Extreme value check
    _check_extreme_values(columns, rows, result)

    # 5. Truncation check
    if row_count >= max_rows:
        result.issues.append(
            f"Result set hit the {max_rows}-row limit. Results may be truncated."
        )
        # This is a warning, not an inconsistency — don't set consistent=False

    return result


def _check_null_density(
    columns: list[str], rows: list[list], result: VerificationResult
) -> None:
    """Flag columns where >50% of values are NULL."""
    if not rows:
        return

    num_rows = len(rows)
    for col_idx, col_name in enumerate(columns):
        null_count = sum(1 for row in rows if row[col_idx] is None)
        density = null_count / num_rows
        if density > 0.5:
            result.add_issue(
                f"Column '{col_name}' has {null_count}/{num_rows} NULL values "
                f"({density:.0%}). Data may be incomplete."
            )


def _check_negative_values(
    columns: list[str], rows: list[list], result: VerificationResult
) -> None:
    """Flag negative values in columns that typically shouldn't have them."""
    for col_idx, col_name in enumerate(columns):
        if col_name.lower() not in NON_NEGATIVE_COLUMNS:
            continue

        for row in rows:
            value = row[col_idx]
            if isinstance(value, (int, float)) and value < 0:
                result.add_issue(
                    f"Column '{col_name}' contains negative value ({value}). "
                    "This may indicate a data or query error."
                )
                break  # One flag per column is enough


def _check_extreme_values(
    columns: list[str], rows: list[list], result: VerificationResult
) -> None:
    """Flag values that exceed 10x the column mean (potential outliers)."""
    if len(rows) < 3:
        return  # Too few rows to detect outliers

    for col_idx, col_name in enumerate(columns):
        numeric_values = []
        for row in rows:
            value = row[col_idx]
            if isinstance(value, (int, float)) and value is not None:
                numeric_values.append(value)

        if len(numeric_values) < 3:
            continue

        mean = sum(numeric_values) / len(numeric_values)
        if mean == 0:
            continue

        for value in numeric_values:
            if abs(value) > abs(mean) * 10:
                result.issues.append(
                    f"Column '{col_name}' contains potential outlier ({value}) "
                    f"which is >10x the mean ({mean:.2f}). Consider reviewing."
                )
                break  # One flag per column
