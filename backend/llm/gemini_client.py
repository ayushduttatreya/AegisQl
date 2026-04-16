"""
Gemini LLM Client — Google Generative AI provider implementation.
"""

import re
import logging

import google.generativeai as genai

from backend.llm.base import BaseLLMClient, LLMError

logger = logging.getLogger("aegisql.llm.gemini")


def _clean_llm_output(text: str) -> str:
    """Strip markdown code fences and extraneous formatting from LLM output.

    Gemini frequently wraps SQL in ```sql ... ``` blocks. This function
    removes all such wrapping reliably.
    """
    text = text.strip()

    # Remove ```sql ... ``` or ``` ... ``` blocks
    pattern = r"```(?:sql|SQL)?\s*\n?(.*?)```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        text = match.group(1).strip()

    # Remove any remaining backtick pairs
    text = text.strip("`").strip()

    return text


class GeminiClient(BaseLLMClient):
    """Google Gemini API client using the google-generativeai SDK."""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash") -> None:
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(
            model_name=model,
            generation_config=genai.GenerationConfig(
                temperature=0.0,
                max_output_tokens=2048,
            ),
        )
        self._model_name = model
        logger.info("GeminiClient initialized with model=%s", model)

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a response via Google Gemini.

        Concatenates system and user prompts (Gemini does not support a
        separate system role in all configurations), then cleans the output.

        Raises:
            LLMError: On empty response, API failure, or unexpected error.
        """
        full_prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"

        try:
            response = self._model.generate_content(full_prompt)

            if not response or not response.text:
                raise LLMError("Gemini returned an empty response")

            cleaned = _clean_llm_output(response.text)

            if not cleaned:
                raise LLMError("Gemini response was empty after cleaning")

            logger.debug("Gemini response (%d chars): %s...", len(cleaned), cleaned[:120])
            return cleaned

        except LLMError:
            raise
        except Exception as e:
            logger.error("Gemini API error: %s", e)
            raise LLMError(f"Gemini API error: {e}") from e
