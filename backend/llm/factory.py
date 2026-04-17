"""
LLM Client Factory — returns the configured provider client.
"""

from backend.config import settings
from backend.llm.base import BaseLLMClient


def get_llm_client() -> BaseLLMClient:
    """Construct and return the LLM client based on configuration.

    Reads settings.llm_provider to determine which backend to use.

    Returns:
        A concrete BaseLLMClient implementation.

    Raises:
        ValueError: If the configured provider is unsupported.
        ValueError: If the required API key is missing.
    """
    provider = settings.llm_provider.lower()

    if provider == "gemini":
        if not settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. "
                "Add it to backend/.env or export it as an environment variable."
            )
        from backend.llm.gemini_client import GeminiClient

        return GeminiClient(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
        )

    elif provider == "openrouter":
        if not settings.openrouter_api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is not set. "
                "Add it to backend/.env or export it as an environment variable."
            )
        from backend.llm.openrouter_client import OpenRouterClient

        return OpenRouterClient(
            api_key=settings.openrouter_api_key,
            model=settings.llm_model,
        )

    raise ValueError(
        f"Unsupported LLM provider: '{provider}'. "
        f"Supported providers: gemini, openrouter"
    )
