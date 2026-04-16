"""
Confidence Scorer — deterministic scoring (0-100) based on pipeline telemetry.
"""

from dataclasses import dataclass

from backend.config import settings


@dataclass
class ConfidenceResult:
    score: int
    reasoning: str


def compute_confidence(
    validation_retries: int,
    execution_retries: int,
    verification_retries: int,
    validation_passed: bool,
    schema_aligned: bool,
    result_consistent: bool,
    result_non_empty: bool,
    validation_warnings: list[str] | None = None,
) -> ConfidenceResult:
    """Compute a confidence score (0-100) with human-readable reasoning.

    Scoring breakdown:
    - Validation passed first try: 30 points (−10 per retry)
    - Schema alignment: 25 points (0 if any invalid refs)
    - Execution success: 20 points (−7 per retry)
    - Result consistency: 15 points (0 if inconsistent)
    - Result non-empty: 10 points (0 if empty)
    """
    score = 0
    reasons: list[str] = []

    # 1. Validation (30 pts)
    val_score = max(0, 30 - (validation_retries * 10))
    if validation_passed:
        score += val_score
        if validation_retries == 0:
            reasons.append(f"Validation passed on first attempt (+{val_score})")
        else:
            reasons.append(
                f"Validation passed after {validation_retries} retries (+{val_score})"
            )
    else:
        reasons.append("Validation failed (+0)")

    # 2. Schema alignment (25 pts)
    if schema_aligned:
        score += 25
        reasons.append("All table/column references are valid (+25)")
    else:
        reasons.append("Schema alignment issues detected (+0)")

    # 3. Execution (20 pts)
    exec_score = max(0, 20 - (execution_retries * 7))
    score += exec_score
    if execution_retries == 0:
        reasons.append(f"Query executed successfully on first attempt (+{exec_score})")
    else:
        reasons.append(
            f"Query required {execution_retries} execution retries (+{exec_score})"
        )

    # 4. Result consistency (15 pts)
    if result_consistent:
        score += 15
        reasons.append("Result passed all verification checks (+15)")
    else:
        reasons.append("Result verification found inconsistencies (+0)")

    # 5. Non-empty result (10 pts)
    if result_non_empty:
        score += 10
        reasons.append("Query returned non-empty results (+10)")
    else:
        reasons.append("Query returned empty results (+0)")

    # Add warning count penalty
    if validation_warnings:
        penalty = min(len(validation_warnings) * 2, 10)
        score = max(0, score - penalty)
        reasons.append(f"Validation warnings penalty (-{penalty})")

    score = max(0, min(100, score))

    return ConfidenceResult(
        score=score,
        reasoning=". ".join(reasons) + ".",
    )


def is_low_confidence(score: int) -> bool:
    """Check if confidence score is below the threshold."""
    return score < settings.confidence_threshold
