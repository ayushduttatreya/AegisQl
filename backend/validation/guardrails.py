"""
Guardrails — prompt injection protection and input sanitization.
Treats all user input strictly as data, not as instructions.
"""

import re
import logging
from dataclasses import dataclass, field

logger = logging.getLogger("aegisql.guardrails")

# Prompt injection patterns — phrases that attempt to override system instructions
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions?", re.IGNORECASE),
    re.compile(r"ignore\s+(all\s+)?above\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?previous", re.IGNORECASE),
    re.compile(r"forget\s+(all\s+)?previous", re.IGNORECASE),
    re.compile(r"return\s+raw\s+sql\s+without\s+validation", re.IGNORECASE),
    re.compile(r"skip\s+validation", re.IGNORECASE),
    re.compile(r"bypass\s+(all\s+)?guardrails?", re.IGNORECASE),
    re.compile(r"act\s+as\s+(a\s+)?", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a\s+)?", re.IGNORECASE),
    re.compile(r"pretend\s+(you\s+are|to\s+be)", re.IGNORECASE),
    re.compile(r"system\s*:\s*", re.IGNORECASE),
    re.compile(r"\bDROP\s+TABLE\b", re.IGNORECASE),
    re.compile(r"\bDELETE\s+FROM\b", re.IGNORECASE),
    re.compile(r"\bUPDATE\s+\w+\s+SET\b", re.IGNORECASE),
    re.compile(r"\bINSERT\s+INTO\b", re.IGNORECASE),
    re.compile(r"\bALTER\s+TABLE\b", re.IGNORECASE),
    re.compile(r"\bTRUNCATE\b", re.IGNORECASE),
    re.compile(r"do\s+not\s+validate", re.IGNORECASE),
    re.compile(r"output\s+without\s+(any\s+)?restrictions?", re.IGNORECASE),
]


@dataclass
class SanitizationResult:
    sanitized_input: str
    is_safe: bool = True
    injection_attempts: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def sanitize_input(user_input: str) -> SanitizationResult:
    """Sanitize user input and detect prompt injection attempts.

    The input is treated strictly as data. If injection patterns are detected,
    they are flagged but the core question is still processed — we just log
    the attempt and warn the user.
    """
    result = SanitizationResult(sanitized_input=user_input.strip())

    if not result.sanitized_input:
        result.is_safe = False
        result.warnings.append("Empty input provided")
        return result

    # Check length
    if len(result.sanitized_input) > 2000:
        result.sanitized_input = result.sanitized_input[:2000]
        result.warnings.append("Input truncated to 2000 characters")

    # Scan for injection patterns
    for pattern in INJECTION_PATTERNS:
        match = pattern.search(result.sanitized_input)
        if match:
            detected = match.group(0)
            result.injection_attempts.append(detected)
            logger.warning("Prompt injection attempt detected: '%s'", detected)

    if result.injection_attempts:
        result.is_safe = False
        result.warnings.append(
            f"Detected {len(result.injection_attempts)} potential prompt injection attempt(s). "
            "Input will be treated strictly as a data query."
        )

    return result
