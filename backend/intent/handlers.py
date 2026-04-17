"""
Response handlers for different intent routes.
"""

from backend.schema.extractor import extract_schema
from backend.config import settings

def handle_casual(query: str) -> dict:
    return {
        "type": "casual",
        "message": "I can help you query and analyze your database. Try asking something like 'Top customers by revenue' or 'Monthly sales trend'.",
        "data": {}
    }

def handle_meta(query: str) -> dict:
    # Use schema extractor dynamically (no hardcoding).
    schema = extract_schema(settings.database_path)
    tables = list(schema.keys())
    
    return {
        "type": "meta",
        "message": "These are the available tables in the database.",
        "data": {
            "tables": tables
        }
    }
