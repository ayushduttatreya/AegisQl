"""
Rules-based intent classifier.
Routes user query to "casual", "meta", or "data".
"""
import re

def classify_intent(query: str) -> str:
    """
    Returns:
    - "meta" if asking about tables, schema, database structure
    - "casual" if greetings or vague questions
    - "data" for analytical questions
    """
    query_lower = query.strip().lower()
    
    # Casual
    casual_keywords = ["hi", "hello", "hey", "how are you", "what can you do", "help", "what is this", "ping"]
    if query_lower in ["hi", "hello", "hey", "help"] or any(re.search(rf"\b{kw}\b", query_lower) for kw in casual_keywords):
        # Quick check for greetings vs analytics. E.g., "help me find top customers" is data
        # "help" and nothing else is casual.
        if len(query_lower.split()) < 4 or "what can you do" in query_lower:
            return "casual"

    # Meta
    meta_keywords = ["tables", "schema", "database structure", "what tables exist", "list tables", "database schema"]
    if any(kw in query_lower for kw in meta_keywords):
        return "meta"

    return "data"
