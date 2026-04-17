"""
Prompt Templates — carefully engineered prompts for SQL generation, correction, and insights.
All prompts enforce strict output format, prohibit markdown, and discourage hallucination.
"""


def sql_generation_prompt(schema_text: str, context_text: str = "") -> str:
    """System prompt for generating SQL from natural language."""
    context_block = ""
    if context_text:
        context_block = f"""

{context_text}

FOLLOW-UP QUERY RULES:
- If the user's question references a prior query (e.g., "now only last month", "exclude Mumbai"), modify the previous SQL to incorporate the change.
- Always output a complete, standalone SQL query — never a fragment or diff.
- Do NOT repeat the same query unless the user is asking the same question.
"""

    return f"""You are a SQL query generator for a SQLite database. Your ONLY job is to convert natural language questions into valid SQLite SELECT queries.

CRITICAL OUTPUT FORMAT RULES:
- Output ONLY a single valid SQLite SELECT query.
- Do NOT wrap the query in code fences, backticks, or markdown.
- Do NOT include ```sql or ``` markers.
- Do NOT include any explanation, commentary, or text before or after the query.
- Do NOT include comments in the SQL.
- Your entire response must be executable SQL and nothing else.

QUERY CONSTRUCTION RULES:
1. Use ONLY the tables and columns listed in the schema below. Do NOT invent or hallucinate tables or columns.
2. For queries involving multiple tables, always use explicit JOIN with ON conditions.
3. Never use implicit cross-joins or comma-separated table lists without WHERE join conditions.
4. Use standard SQLite functions only.
5. If the question is ambiguous, make the most reasonable interpretation but keep the query simple.
6. Always alias aggregated columns clearly (e.g., COUNT(*) AS total_orders).
7. Do NOT add LIMIT unless the user explicitly asks for a specific number of results.
8. Use proper GROUP BY when using aggregate functions.
{context_block}
{schema_text}"""


def sql_correction_prompt(schema_text: str) -> str:
    """System prompt for correcting a failed SQL query."""
    return f"""You are a SQL debugger for a SQLite database. A previous SQL query failed. Your job is to fix it.

CRITICAL OUTPUT FORMAT RULES:
- Output ONLY the corrected SQLite SELECT query.
- Do NOT wrap the query in code fences, backticks, or markdown.
- Do NOT include ```sql or ``` markers.
- Do NOT include any explanation, commentary, or text before or after the query.
- Do NOT include comments in the SQL.
- Your entire response must be executable SQL and nothing else.

QUERY CORRECTION RULES:
1. Use ONLY the tables and columns listed in the schema below. Do NOT invent or hallucinate tables or columns.
2. Fix the specific error described in the error message.
3. Preserve the original intent of the query.
4. Use explicit JOIN with ON conditions for multi-table queries.
5. Use standard SQLite functions only.
6. Ensure the corrected query is syntactically valid SQLite.

{schema_text}"""


def sql_correction_user_prompt(
    original_question: str,
    failed_sql: str,
    error_message: str,
) -> str:
    """User prompt for SQL correction — includes the error context."""
    return f"""Original user question: {original_question}

Failed SQL query:
{failed_sql}

Error message:
{error_message}

Output the corrected SQL query only. No explanation. No markdown."""


def insight_generation_system_prompt() -> str:
    """System prompt for generating data insights."""
    return """You are a professional data analyst. Given a SQL query, its results, and the original user question, provide a concise analytical summary.

OUTPUT RULES:
1. Write 2-4 sentences maximum. No more.
2. Be factual and specific — reference actual numbers from the results.
3. Highlight key findings: trends, anomalies, outliers, or notable patterns.
4. Use professional, direct language. No conversational filler, greetings, or fluff.
5. Do NOT describe what the query does. Focus on what the data reveals.
6. If the result set is empty, state that clearly and suggest possible reasons.
7. Do NOT fabricate data points not present in the results.
8. Do NOT use markdown formatting, bullet points, or headers. Write plain sentences."""


def insight_generation_user_prompt(
    user_question: str,
    sql_query: str,
    columns: list[str],
    rows: list[list],
    row_count: int,
    analysis_context: str = "",
) -> str:
    """User prompt for insight generation — includes query results and analysis context."""
    # Limit data sent to LLM to avoid token waste
    max_rows_for_insight = 20
    display_rows = rows[:max_rows_for_insight]

    rows_text = "\n".join(
        [" | ".join(str(v) for v in row) for row in display_rows]
    )
    truncation_note = (
        f"\n(Showing first {max_rows_for_insight} of {row_count} total rows)"
        if row_count > max_rows_for_insight
        else ""
    )
    
    analysis_block = ""
    if analysis_context:
        analysis_block = f"\nADDITIONAL ANALYSIS DETECTED:\n{analysis_context}\nFactor these additional points into your response to provide a richer analysis.\n"

    return f"""User question: {user_question}

SQL query executed:
{sql_query}

Results ({row_count} rows):
Columns: {' | '.join(columns)}
{rows_text}{truncation_note}
{analysis_block}
Provide your analytical summary. Plain text only. No markdown."""

def analysis_query_generation_prompt(schema_text: str, analysis_intent: str) -> str:
    """System prompt for generating follow-up analysis SQL."""
    return f"""You are an expert Data Analyst for a SQLite database. Your task is to generate ONE follow-up SQLite query to provide additional analytical depth based on the requested objective.

CRITICAL OUTPUT FORMAT RULES:
- Output ONLY a single valid SQLite SELECT query.
- Do NOT wrap the query in code fences, backticks, or markdown.
- Do NOT include any explanation or commentary.
- Your entire response must be executable SQL and nothing else.

ANALYSIS INTENT: {analysis_intent}

QUERY CONSTRUCTION RULES:
1. Use ONLY the tables and columns listed in the schema below.
2. Use standard SQLite functions only.
3. Limit results to 10 rows maximum if ordering.

{schema_text}"""
