"""
Insight Engine — generates concise, professional data analysis using the LLM.
Falls back to template-based insights on LLM failure.
"""

import logging

from backend.llm.base import BaseLLMClient, LLMError
from backend.llm.prompts import (
    insight_generation_system_prompt,
    insight_generation_user_prompt,
)

logger = logging.getLogger("aegisql.insights")


def generate_insight(
    llm: BaseLLMClient,
    user_question: str,
    sql_query: str,
    columns: list[str],
    rows: list[list],
    row_count: int,
    analysis_context: str = "",
) -> str:
    """Generate a professional data insight from query results.

    Falls back to template-based insight if LLM fails.
    """
    # For empty results, use template
    if row_count == 0:
        return _empty_result_insight(user_question)

    try:
        system_prompt = insight_generation_system_prompt()
        user_prompt = insight_generation_user_prompt(
            user_question=user_question,
            sql_query=sql_query,
            columns=columns,
            rows=rows,
            row_count=row_count,
            analysis_context=analysis_context,
        )

        insight = llm.generate(system_prompt, user_prompt)
        logger.info("Insight generated successfully via LLM")
        return insight

    except LLMError as e:
        logger.warning("LLM insight generation failed, using template: %s", e)
        return _fallback_insight(columns, rows, row_count)


def _empty_result_insight(user_question: str) -> str:
    """Template for empty result sets."""
    return (
        f"The query for \"{user_question}\" returned no results. "
        "This may indicate that no data matches the specified criteria, "
        "or the filtering conditions are too restrictive."
    )


def _fallback_insight(columns: list[str], rows: list[list], row_count: int) -> str:
    """Template-based fallback when LLM is unavailable."""
    parts = [f"Query returned {row_count} row(s) across {len(columns)} column(s)."]

    # Add basic numeric summaries
    for col_idx, col_name in enumerate(columns):
        numeric_values = [
            row[col_idx]
            for row in rows
            if isinstance(row[col_idx], (int, float))
        ]
        if numeric_values:
            min_val = min(numeric_values)
            max_val = max(numeric_values)
            avg_val = sum(numeric_values) / len(numeric_values)
            parts.append(
                f"{col_name}: min={min_val:.2f}, max={max_val:.2f}, avg={avg_val:.2f}."
            )

    return " ".join(parts)
