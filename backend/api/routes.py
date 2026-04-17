"""
AegisQL API Routes — FastAPI endpoint definitions.
"""

import logging
from pydantic import BaseModel, Field

from fastapi import APIRouter, HTTPException

from backend.config import settings
from backend.schema.extractor import extract_schema, schema_to_prompt_text
from backend.llm.factory import get_llm_client
from backend.graph.state_machine import StateMachine
from backend.memory.manager import MemoryManager
from backend.intent.classifier import classify_intent
from backend.intent.handlers import handle_casual, handle_meta

def should_use_memory(query: str) -> bool:
    q = query.lower()

    # DO NOT use memory for:
    if len(q.strip()) < 5:
        return False

    if any(x in q for x in ["hi", "hello", "hey", "yo"]):
        return False

    if any(x in q for x in ["table", "schema", "database", "foreign key"]):
        return False

    return True

logger = logging.getLogger("aegisql.api")

router = APIRouter(prefix="/api", tags=["aegisql"])

# ── Lazy-initialized singletons ───────────────────────────────────────

_schema = None
_llm = None
_machine = None
_memory: MemoryManager | None = None


def _get_schema():
    global _schema
    if _schema is None:
        _schema = extract_schema(settings.database_path)
    return _schema


def _get_llm():
    global _llm
    if _llm is None:
        _llm = get_llm_client()
    return _llm


def _get_machine():
    global _machine
    if _machine is None:
        _machine = StateMachine(schema=_get_schema(), llm=_get_llm())
    return _machine


def _get_memory():
    global _memory
    if _memory is None:
        _memory = MemoryManager()
    return _memory


# ── Request / Response Models ─────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000, description="Natural language query")
    session_id: str | None = Field(None, description="Session ID for conversational memory (optional)")


class ResultData(BaseModel):
    columns: list[str] = []
    rows: list[list] = []
    row_count: int = 0


class LogEntryResponse(BaseModel):
    state: str
    message: str
    timestamp: str


class SessionHistoryEntry(BaseModel):
    user_query: str
    validated_sql: str
    tables_used: list[str]
    timestamp: str


class QueryResponse(BaseModel):
    query: str
    generated_sql: str
    validated_sql: str
    result: ResultData
    insight: str
    analysis: dict = {}
    confidence_score: int
    confidence_reason: str
    warnings: list[str]
    logs: list[LogEntryResponse]
    is_error: bool
    error_message: str
    session_id: str
    session_history: list[SessionHistoryEntry]


class RoutedQueryResponse(BaseModel):
    type: str
    message: str
    data: dict | QueryResponse | None = None
    trace: list[dict] = []
    warnings: list[str] = []


class SchemaColumnResponse(BaseModel):
    name: str
    dtype: str
    notnull: bool
    primary_key: bool


class SchemaForeignKeyResponse(BaseModel):
    from_column: str
    to_table: str
    to_column: str


class SchemaTableResponse(BaseModel):
    name: str
    columns: list[SchemaColumnResponse]
    foreign_keys: list[SchemaForeignKeyResponse]


class SchemaResponse(BaseModel):
    tables: list[SchemaTableResponse]
    prompt_text: str


class HealthResponse(BaseModel):
    status: str
    database: str
    tables: int
    redis_connected: bool


class SessionResponse(BaseModel):
    session_id: str
    history: list[SessionHistoryEntry]


# ── Endpoints ─────────────────────────────────────────────────────────

@router.post("/query", response_model=RoutedQueryResponse)
async def process_query(request: QueryRequest):
    """Process a natural language query through the full AegisQL pipeline."""
    logger.info("Received query: %s", request.query[:100])

    if not request.query or not request.query.strip():
         return {
            "type": "casual",
            "message": "I didn't understand that. Try asking about your data.",
            "data": None,
            "warnings": [],
            "trace": []
        }

    try:
        intent = classify_intent(request.query)
        use_memory = should_use_memory(request.query)
        
        print("QUERY:", request.query)
        print("INTENT:", intent)
        print("USING MEMORY:", use_memory)

        if intent == "casual":
            return handle_casual(request.query)

        if intent == "meta":
            return handle_meta(request.query)

        assert intent == "data"
        # ONLY this goes to pipeline
        machine = _get_machine()
        memory = _get_memory()

        # Session management
        session_id = request.session_id or ""
        if session_id and memory.is_available:
            existing = memory.get_session(session_id)
            if existing is None:
                # Invalid session_id — create fresh
                session_id = memory.create_session()
        elif not session_id and memory.is_available:
            session_id = memory.create_session()

        # Build context from session history
        memory_context = ""
        if session_id and memory.is_available and use_memory:
            memory_context = memory.get_context_prompt_block(session_id)
            if memory_context:
                logger.info("Session %s: injecting context (%d chars)", session_id, len(memory_context))

        # Run pipeline with context
        ctx = machine.run(
            user_query=request.query,
            session_id=session_id,
            memory_context=memory_context,
        )

        # Store interaction in session (only if using memory)
        if session_id and memory.is_available and use_memory:
            memory.append_interaction(
                session_id=session_id,
                user_query=request.query,
                generated_sql=ctx.generated_sql,
                validated_sql=ctx.validated_sql,
            )

        # Build session history for response
        session_history: list[SessionHistoryEntry] = []
        if session_id and memory.is_available:
            interactions = memory.get_last_context(session_id, n=5)
            session_history = [
                SessionHistoryEntry(
                    user_query=i.user_query,
                    validated_sql=i.validated_sql,
                    tables_used=i.tables_used,
                    timestamp=i.timestamp,
                )
                for i in interactions
            ]

        # Build response
        result_data = ResultData()
        if ctx.execution_result and ctx.execution_result.success:
            result_data = ResultData(
                columns=ctx.execution_result.columns,
                rows=ctx.execution_result.rows,
                row_count=ctx.execution_result.row_count,
            )

        logs = [
            LogEntryResponse(
                state=entry.state,
                message=entry.message,
                timestamp=entry.timestamp,
            )
            for entry in ctx.logs
        ]

        query_res = QueryResponse(
            query=ctx.user_query,
            generated_sql=ctx.generated_sql,
            validated_sql=ctx.validated_sql,
            result=result_data,
            insight=ctx.insight,
            analysis=ctx.analysis_context,
            confidence_score=ctx.confidence.score if ctx.confidence else 0,
            confidence_reason=ctx.confidence.reasoning if ctx.confidence else "",
            warnings=ctx.warnings,
            logs=logs,
            is_error=ctx.is_error,
            error_message=ctx.error_message,
            session_id=session_id,
            session_history=session_history,
        )

        return RoutedQueryResponse(
            type="data",
            message="Query processed successfully." if not ctx.is_error else "Pipeline execution failed.",
            data=query_res,
            trace=ctx.trace
        )

    except Exception as e:
        logger.exception("Pipeline error: %s", e)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")


@router.post("/session/new")
async def create_session():
    """Create a new conversational session."""
    memory = _get_memory()
    if not memory.is_available:
        return {"session_id": "", "message": "Redis not available — operating in stateless mode"}
    session_id = memory.create_session()
    return {"session_id": session_id}


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a conversational session."""
    memory = _get_memory()
    memory.delete_session(session_id)
    return {"deleted": True, "session_id": session_id}


@router.get("/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """Get session history."""
    memory = _get_memory()
    session = memory.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    history = [
        SessionHistoryEntry(
            user_query=i.user_query,
            validated_sql=i.validated_sql,
            tables_used=i.tables_used,
            timestamp=i.timestamp,
        )
        for i in session.history
    ]
    return SessionResponse(session_id=session_id, history=history)


@router.get("/schema", response_model=SchemaResponse)
async def get_schema():
    """Return the dynamically extracted database schema."""
    schema = _get_schema()

    tables = []
    for table_name, table_info in schema.items():
        tables.append(
            SchemaTableResponse(
                name=table_info.name,
                columns=[
                    SchemaColumnResponse(
                        name=col.name,
                        dtype=col.dtype,
                        notnull=col.notnull,
                        primary_key=col.primary_key,
                    )
                    for col in table_info.columns
                ],
                foreign_keys=[
                    SchemaForeignKeyResponse(
                        from_column=fk.from_column,
                        to_table=fk.to_table,
                        to_column=fk.to_column,
                    )
                    for fk in table_info.foreign_keys
                ],
            )
        )

    return SchemaResponse(
        tables=tables,
        prompt_text=schema_to_prompt_text(schema),
    )


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    memory = _get_memory()
    try:
        schema = _get_schema()
        return HealthResponse(
            status="healthy",
            database=settings.database_path,
            tables=len(schema),
            redis_connected=memory.is_available,
        )
    except Exception as e:
        return HealthResponse(
            status=f"unhealthy: {e}",
            database=settings.database_path,
            tables=0,
            redis_connected=False,
        )
