"""
Response handlers for different intent routes.
"""

from backend.schema.extractor import extract_schema
from backend.config import settings

def handle_casual(query: str):
    return {
        "type": "casual",
        "message": "Hello. I can help you analyze your database. Try asking about revenue, customers, or trends.",
        "data": None,
        "trace": [],
        "warnings": []
    }

def handle_meta(query: str) -> dict:
    # Use schema extractor dynamically (no hardcoding).
    schema = extract_schema(settings.database_path)
    
    if "foreign key" in query.lower() or "relationships" in query.lower():
        fks = []
        for table_name, table_info in schema.items():
            for fk in table_info.foreign_keys:
                fks.append(f"{table_name} ({fk.from_column}) -> {fk.to_table} ({fk.to_column})")
        return {
            "type": "meta",
            "message": "These are the foreign key relationships in the database:",
            "data": {
                "tables": fks
            },
            "trace": [],
            "warnings": []
        }

    tables = list(schema.keys())
    
    return {
        "type": "meta",
        "message": "These are the available tables in the database.",
        "data": {
            "tables": tables
        },
        "trace": [],
        "warnings": []
    }
