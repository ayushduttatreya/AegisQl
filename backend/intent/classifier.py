"""
Rules-based intent classifier.
Routes user query to "casual", "meta", or "data".
"""
import re

def classify_intent(query: str) -> str:
    q = query.strip().lower()

    # CASUAL
    if re.match(r"^(hi+|helo+|hello+|hey+|yo+)$", q):
        return "casual"

    if any(x in q for x in ["how are you", "what can you do", "help"]):
        return "casual"

    # META
    if any(x in q for x in ["tables", "schema", "database", "foreign key"]):
        return "meta"

    return "data"
