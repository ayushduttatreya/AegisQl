"""
Base LLM Client — abstract interface for all LLM providers.
"""

from abc import ABC, abstractmethod


class BaseLLMClient(ABC):
    """Abstract base class for LLM provider clients.

    All providers must implement the generate() method with identical
    semantics: accept a system prompt and user prompt, return raw text.
    """

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a response from the LLM.

        Args:
            system_prompt: System-level instructions (role, rules, schema).
            user_prompt: The user's actual request or data context.

        Returns:
            The LLM's response text, stripped of whitespace.

        Raises:
            LLMError: On any API or generation failure.
        """
        raise NotImplementedError


class LLMError(Exception):
    """Raised when the LLM fails to produce a valid response."""
