"""
AegisQL State Machine — orchestrates the full NL→SQL pipeline.
Custom implementation with explicit state transitions, retry logic, and logging.
"""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from backend.config import settings
from backend.schema.extractor import SchemaMap, schema_to_prompt_text
from backend.llm.base import BaseLLMClient, LLMError
from backend.llm.prompts import (
    sql_generation_prompt,
    sql_correction_prompt,
    sql_correction_user_prompt,
)
from backend.validation.validator import validate_sql, ValidationResult
from backend.validation.guardrails import sanitize_input
from backend.execution.executor import execute_query, ExecutionResult
from backend.verification.verifier import verify_results, VerificationResult
from backend.insights.engine import generate_insight
from backend.confidence.scorer import compute_confidence, is_low_confidence, ConfidenceResult
from backend.analysis.engine import analyze, generate_analysis_queries

logger = logging.getLogger("aegisql.graph")


class PipelineState(str, Enum):
    USER_INPUT = "USER_INPUT"
    GENERATE_SQL = "GENERATE_SQL"
    VALIDATE_SQL = "VALIDATE_SQL"
    FIX_SQL = "FIX_SQL"
    EXECUTE_SQL = "EXECUTE_SQL"
    VERIFY_RESULTS = "VERIFY_RESULTS"
    ANALYZE_DATA = "ANALYZE_DATA"
    GENERATE_INSIGHTS = "GENERATE_INSIGHTS"
    COMPUTE_CONFIDENCE = "COMPUTE_CONFIDENCE"
    FINAL_RESPONSE = "FINAL_RESPONSE"


@dataclass
class LogEntry:
    state: str
    message: str
    timestamp: str


@dataclass
class PipelineContext:
    """Tracks all state throughout the pipeline execution."""
    # Input
    user_query: str = ""
    sanitized_query: str = ""

    # Session
    session_id: str = ""
    memory_context: str = ""

    # SQL
    generated_sql: str = ""
    validated_sql: str = ""

    # Validation
    validation_errors: list[str] = field(default_factory=list)
    validation_warnings: list[str] = field(default_factory=list)
    validation_passed: bool = False
    schema_aligned: bool = True

    # Execution
    execution_result: ExecutionResult | None = None
    execution_error: str | None = None

    # Verification
    verification_result: VerificationResult | None = None

    # Output
    insight: str = ""
    analysis_context: dict = field(default_factory=dict)
    confidence: ConfidenceResult | None = None
    warnings: list[str] = field(default_factory=list)

    # Control
    state: PipelineState = PipelineState.USER_INPUT
    validation_retries: int = 0
    execution_retries: int = 0
    verification_retries: int = 0
    max_retries: int = 3
    error_message: str = ""
    is_error: bool = False

    # Observability
    logs: list[LogEntry] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)
    start_time: float = 0.0

    def log(self, message: str) -> None:
        """Add a log entry for the current state."""
        entry = LogEntry(
            state=self.state.value,
            message=message,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        self.logs.append(entry)
        logger.info("[%s] %s", self.state.value, message)

    def append_trace(self, step: str, status: str, message: str = "") -> None:
        """Add structured trace point."""
        t = {"step": step, "status": status}
        if message:
            t["message"] = message
        self.trace.append(t)


class StateMachine:
    """Orchestrates the AegisQL pipeline through well-defined state transitions."""

    def __init__(self, schema: SchemaMap, llm: BaseLLMClient) -> None:
        self._schema = schema
        self._llm = llm
        self._schema_text = schema_to_prompt_text(schema)

    def run(self, user_query: str, session_id: str = "", memory_context: str = "") -> PipelineContext:
        """Execute the full pipeline for a user query.

        Args:
            user_query: The natural language question.
            session_id: Optional session identifier for conversational memory.
            memory_context: Optional context block from previous interactions.

        Returns the final PipelineContext with all results and logs.
        """
        ctx = PipelineContext(
            user_query=user_query,
            session_id=session_id,
            memory_context=memory_context,
            max_retries=settings.max_retries,
            start_time=time.time(),
        )

        # State machine loop
        while ctx.state != PipelineState.FINAL_RESPONSE:
            handler = self._get_handler(ctx.state)
            next_state = handler(ctx)
            ctx.state = next_state

        # Final log
        elapsed = time.time() - ctx.start_time
        ctx.log(f"Pipeline complete in {elapsed:.2f}s")

        return ctx

    def _get_handler(self, state: PipelineState):
        """Map state to handler method."""
        handlers = {
            PipelineState.USER_INPUT: self._handle_user_input,
            PipelineState.GENERATE_SQL: self._handle_generate_sql,
            PipelineState.VALIDATE_SQL: self._handle_validate_sql,
            PipelineState.FIX_SQL: self._handle_fix_sql,
            PipelineState.EXECUTE_SQL: self._handle_execute_sql,
            PipelineState.VERIFY_RESULTS: self._handle_verify_results,
            PipelineState.ANALYZE_DATA: self._handle_analyze_data,
            PipelineState.GENERATE_INSIGHTS: self._handle_generate_insights,
            PipelineState.COMPUTE_CONFIDENCE: self._handle_compute_confidence,
        }
        return handlers[state]

    # ── State Handlers ─────────────────────────────────────────────────

    def _handle_user_input(self, ctx: PipelineContext) -> PipelineState:
        """Sanitize user input and check for prompt injection."""
        ctx.log(f"Processing user query: {ctx.user_query[:100]}...")

        sanitization = sanitize_input(ctx.user_query)
        ctx.sanitized_query = sanitization.sanitized_input
        ctx.warnings.extend(sanitization.warnings)

        if not sanitization.sanitized_input:
            ctx.is_error = True
            ctx.error_message = "Empty or invalid input"
            ctx.log("Input rejected: empty or invalid")
            return PipelineState.FINAL_RESPONSE

        if sanitization.injection_attempts:
            ctx.log(
                f"Prompt injection detected: {sanitization.injection_attempts}. "
                "Proceeding with sanitized input."
            )

        return PipelineState.GENERATE_SQL

    def _handle_generate_sql(self, ctx: PipelineContext) -> PipelineState:
        """Generate SQL from natural language using the LLM."""
        ctx.log("Generating SQL via LLM...")

        try:
            system_prompt = sql_generation_prompt(self._schema_text, context_text=ctx.memory_context)
            user_prompt = ctx.sanitized_query

            sql = self._llm.generate(system_prompt, user_prompt)
            ctx.generated_sql = sql
            ctx.log(f"SQL generated: {sql[:200]}")
            ctx.append_trace("GENERATE_SQL", "success", "SQL query generated")

            return PipelineState.VALIDATE_SQL

        except LLMError as e:
            ctx.is_error = True
            ctx.error_message = f"Failed to generate SQL: {e}"
            ctx.log(ctx.error_message)
            ctx.append_trace("GENERATE_SQL", "failed", ctx.error_message)
            return PipelineState.FINAL_RESPONSE

    def _handle_validate_sql(self, ctx: PipelineContext) -> PipelineState:
        """Validate the generated SQL against the schema and safety rules."""
        sql_to_validate = ctx.generated_sql
        ctx.log(f"Validating SQL (attempt {ctx.validation_retries + 1})...")

        result: ValidationResult = validate_sql(
            sql_to_validate, self._schema, settings.max_rows
        )

        ctx.validation_warnings.extend(result.warnings)
        ctx.warnings.extend(result.warnings)

        if result.valid:
            ctx.validation_passed = True
            ctx.validated_sql = result.modified_sql or sql_to_validate
            ctx.validation_errors = []
            ctx.log("Validation passed")
            if result.modified_sql and result.modified_sql != sql_to_validate:
                ctx.append_trace("VALIDATE_SQL", "fixed", "Added constraints (LIMIT)")
            else:
                ctx.append_trace("VALIDATE_SQL", "success")
            return PipelineState.EXECUTE_SQL
        else:
            ctx.validation_errors = result.errors
            ctx.schema_aligned = not any(
                "does not exist" in err for err in result.errors
            )
            ctx.log(f"Validation failed: {result.errors}")

            if not ctx.schema_aligned:
                ctx.is_error = True
                ctx.error_message = (
                    "Schema mismatch detected: The referenced tables or columns do not exist. "
                    f"Errors: {'; '.join(result.errors)}"
                )
                ctx.log("Validation failed without retry due to schema mismatch.")
                ctx.append_trace("VALIDATE_SQL", "failed", "Schema mismatch detected")
                return PipelineState.FINAL_RESPONSE

            if ctx.validation_retries < ctx.max_retries:
                return PipelineState.FIX_SQL
            else:
                ctx.is_error = True
                ctx.error_message = (
                    f"Validation failed after {ctx.max_retries} retries. "
                    f"Errors: {'; '.join(result.errors)}"
                )
                ctx.log(ctx.error_message)
                return PipelineState.FINAL_RESPONSE

    def _handle_fix_sql(self, ctx: PipelineContext) -> PipelineState:
        """Use the LLM to fix a failed SQL query."""
        ctx.validation_retries += 1
        error_context = "; ".join(ctx.validation_errors) if ctx.validation_errors else ctx.execution_error or "Unknown error"

        ctx.log(
            f"Attempting SQL fix (retry {ctx.validation_retries}/{ctx.max_retries}). "
            f"Error: {error_context[:200]}"
        )

        try:
            system_prompt = sql_correction_prompt(self._schema_text)
            user_prompt = sql_correction_user_prompt(
                original_question=ctx.sanitized_query,
                failed_sql=ctx.generated_sql,
                error_message=error_context,
            )

            fixed_sql = self._llm.generate(system_prompt, user_prompt)
            ctx.generated_sql = fixed_sql
            ctx.log(f"Fixed SQL: {fixed_sql[:200]}")

            return PipelineState.VALIDATE_SQL

        except LLMError as e:
            ctx.is_error = True
            ctx.error_message = f"Failed to fix SQL: {e}"
            ctx.log(ctx.error_message)
            return PipelineState.FINAL_RESPONSE

    def _handle_execute_sql(self, ctx: PipelineContext) -> PipelineState:
        """Execute the validated SQL against the database."""
        ctx.log("Executing SQL...")

        result: ExecutionResult = execute_query(ctx.validated_sql)
        ctx.execution_result = result

        if result.success:
            ctx.log(f"Execution successful: {result.row_count} rows")
            ctx.append_trace("EXECUTE_SQL", "success")
            return PipelineState.VERIFY_RESULTS
        else:
            ctx.execution_error = result.error
            ctx.log(f"Execution failed: {result.error}")

            if ctx.execution_retries < ctx.max_retries:
                ctx.execution_retries += 1
                return PipelineState.FIX_SQL
            else:
                ctx.is_error = True
                ctx.error_message = (
                    f"Execution failed after {ctx.max_retries} retries. "
                    f"Error: {result.error}"
                )
                ctx.log(ctx.error_message)
                ctx.append_trace("EXECUTE_SQL", "failed", result.error)
                return PipelineState.FINAL_RESPONSE

    def _handle_verify_results(self, ctx: PipelineContext) -> PipelineState:
        """Verify query results for consistency and sanity."""
        ctx.log("Verifying results...")

        exec_result = ctx.execution_result
        if exec_result is None:
            ctx.is_error = True
            ctx.error_message = "No execution result to verify"
            return PipelineState.FINAL_RESPONSE

        verification: VerificationResult = verify_results(
            columns=exec_result.columns,
            rows=exec_result.rows,
            row_count=exec_result.row_count,
            max_rows=settings.max_rows,
        )

        ctx.verification_result = verification

        if verification.issues:
            ctx.warnings.extend(verification.issues)
            ctx.log(f"Verification issues: {verification.issues}")

        if not verification.consistent and ctx.verification_retries < ctx.max_retries:
            ctx.verification_retries += 1
            ctx.log(
                f"Inconsistent results, regenerating SQL "
                f"(retry {ctx.verification_retries}/{ctx.max_retries})"
            )
            return PipelineState.GENERATE_SQL

        if not verification.consistent:
            ctx.log("Results inconsistent but max retries reached. Proceeding with warning.")
            ctx.warnings.append(
                "Results may be unreliable — verification checks failed after maximum retries."
            )
            ctx.append_trace("VERIFY_RESULTS", "failed", "Sanity checks failed")
        else:
            ctx.append_trace("VERIFY_RESULTS", "success")

        return PipelineState.ANALYZE_DATA

    def _handle_analyze_data(self, ctx: PipelineContext) -> PipelineState:
        """Execute background queries via the Analysis Engine to deepen contextual insights."""
        ctx.log("Starting multi-query data analysis...")
        ctx.append_trace("ANALYSIS_GENERATION", "success")

        strategies = analyze(ctx.user_query, self._llm, self._schema_text)
        if not strategies:
            ctx.log("No extra analysis strategies identified.")
            return PipelineState.GENERATE_INSIGHTS

        queries = generate_analysis_queries(strategies, self._llm, self._schema_text)
        analysis_context = {}

        for n in queries:
            name = n["name"]
            sql_to_execute = n["query"]
            ctx.log(f"Analyzing {name} with query: {sql_to_execute[:100]}...")

            val_result = validate_sql(sql_to_execute, self._schema, settings.max_rows)
            if not val_result.valid:
                ctx.log(f"Analysis validation failed for {name}, skipping. Errors: {val_result.errors}")
                continue

            exec_result = execute_query(val_result.modified_sql or sql_to_execute)
            if exec_result.success:
                analysis_context[name] = {"columns": exec_result.columns, "rows": exec_result.rows}
                ctx.log(f"Analysis '{name}' complete: {exec_result.row_count} rows.")
            else:
                ctx.log(f"Analysis '{name}' execution failed, skipping. Error: {exec_result.error}")

        ctx.analysis_context = analysis_context
        ctx.append_trace("ANALYSIS_EXECUTION", "success")
        return PipelineState.GENERATE_INSIGHTS

    def _handle_generate_insights(self, ctx: PipelineContext) -> PipelineState:
        """Generate insights from the query results."""
        ctx.log("Generating insights...")

        exec_result = ctx.execution_result
        if exec_result is None:
            ctx.insight = "Unable to generate insights: no execution result."
            return PipelineState.COMPUTE_CONFIDENCE

        analysis_text = ""
        if ctx.analysis_context:
            blocks = []
            for name, data in ctx.analysis_context.items():
                cols = " | ".join(data["columns"])
                rows = "\n".join([" | ".join(str(v) for v in row) for row in data["rows"][:5]])
                blocks.append(f"[{name.upper()}]\nColumns: {cols}\n{rows}")
            analysis_text = "\n\n".join(blocks)

        ctx.insight = generate_insight(
            llm=self._llm,
            user_question=ctx.sanitized_query,
            sql_query=ctx.validated_sql,
            columns=exec_result.columns,
            rows=exec_result.rows,
            row_count=exec_result.row_count,
            analysis_context=analysis_text,
        )
        ctx.log("Insights generated")
        ctx.append_trace("GENERATE_INSIGHTS", "success")

        return PipelineState.COMPUTE_CONFIDENCE

    def _handle_compute_confidence(self, ctx: PipelineContext) -> PipelineState:
        """Compute confidence score and finalize."""
        ctx.log("Computing confidence score...")

        verification = ctx.verification_result
        exec_result = ctx.execution_result

        ctx.confidence = compute_confidence(
            validation_retries=ctx.validation_retries,
            execution_retries=ctx.execution_retries,
            verification_retries=ctx.verification_retries,
            validation_passed=ctx.validation_passed,
            schema_aligned=ctx.schema_aligned,
            result_consistent=verification.consistent if verification else False,
            result_non_empty=(exec_result.row_count > 0) if exec_result else False,
            validation_warnings=ctx.validation_warnings,
        )

        ctx.log(f"Confidence: {ctx.confidence.score}/100")

        if is_low_confidence(ctx.confidence.score):
            ctx.warnings.append(
                f"Low confidence score ({ctx.confidence.score}/100). "
                "Results should be reviewed manually."
            )

        return PipelineState.FINAL_RESPONSE
