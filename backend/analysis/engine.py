"""
Multi-Query Analysis Engine — conducts background SQL operations to deepen context
before generating data insights.
"""

import logging
from backend.llm.base import BaseLLMClient, LLMError
from backend.llm.prompts import analysis_query_generation_prompt

logger = logging.getLogger("aegisql.analysis")

def analyze(query: str, llm: BaseLLMClient, schema_text: str) -> list[dict]:
    """
    Determine analysis strategy based on the query, returning a list of rules and intent strings.
    We limit the return objects to max 2 background queries to minimize latency.
    """
    query_lower = query.strip().lower()
    strategies = []
    
    # CASE 1: AGGREGATION (count, sum, revenue, total)
    if any(kw in query_lower for kw in ["count", "sum", "revenue", "total", "average"]):
        strategies.append(
            {"name": "aggregations", "intent": f"Compute the overall comparative baseline summary for metrics related to '{query}'"}
        )

    # CASE 2: TOP / RANKING
    if any(kw in query_lower for kw in ["top", "highest", "best", "most", "rank"]):
        strategies.append(
            {"name": "comparisons", "intent": f"Calculate the proportion or contribution volume represented by the entities in '{query}' compared to the total."}
        )

    # CASE 3: TIME-BASED
    if any(kw in query_lower for kw in ["month", "year", "trend", "daily", "weekly", "history"]):
        strategies.append(
            {"name": "trends", "intent": f"Detect growth or decline comparing consecutive periods for the metric in '{query}'."}
        )

    # CASE 4: GENERIC (if no strategies matched)
    if not strategies:
        strategies.append(
            {"name": "stats", "intent": f"Find average, min, and maximum baseline metrics for the domain of '{query}' to provide scale."}
        )
        
    return strategies[:2]

def generate_analysis_queries(strategies: list[dict], llm: BaseLLMClient, schema_text: str) -> list[dict]:
    """
    Use the LLM to generate the actual SQL queries for each analysis strategy intent.
    Returns: [{"name": str, "query": str}, ...]
    """
    analysis_nodes = []
    for strat in strategies:
        try:
            system_prompt = analysis_query_generation_prompt(schema_text, strat["intent"])
            sql = llm.generate(system_prompt, user_prompt=f"Generate analysis for: {strat['intent']}")
            analysis_nodes.append({"name": strat["name"], "query": sql})
        except LLMError as e:
            logger.warning(f"Failed to generate analysis SQL for {strat['name']}: {e}")
            continue
            
    return analysis_nodes
