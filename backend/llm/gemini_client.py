"""
Gemini LLM Client — Google GenAI provider implementation.
"""

import re
import logging

from google import genai
from google.genai import types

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
    """Google Gemini API client using the new google.genai SDK."""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash") -> None:
        self.client = genai.Client(api_key=api_key)
        self._model_name = model
        logger.info("GeminiClient initialized with new GenAI SDK model=%s", model)

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a response via Google Gemini.

        Concatenates system and user prompts and cleans the output.

        Raises:
            LLMError: On empty response, API failure, or unexpected error.
        """
        full_prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"

        try:
            response = self.client.models.generate_content(
                model=self._model_name,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    max_output_tokens=2048,
                ),
            )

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
