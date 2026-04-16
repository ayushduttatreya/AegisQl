"""
LLM Client — backwards-compatible re-exports from the provider abstraction.

This module exists so that imports like `from backend.llm.client import LLMClient, LLMError`
continue to work throughout the codebase. LLMClient is now an alias for BaseLLMClient.
"""

from backend.llm.base import BaseLLMClient as LLMClient, LLMError  # noqa: F401

__all__ = ["LLMClient", "LLMError"]
